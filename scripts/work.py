"""Start a Claude Code session in a repo for one task, and install what such a session needs."""

import json
import re
import subprocess
from pathlib import Path

import standup

PLUGIN = Path(__file__).resolve().parent.parent
SKILL = PLUGIN / "skills" / "setup" / "assets" / "standup-task.md"
MARK = "<!-- Installed by Standup for "


def command(hub):
    return f'uv run --script "{(hub / ".standup" / "agent.py").as_posix()}"'


def refresh(hub):
    """Keep the hub's copy of the agent script the same as the plugin's."""
    source, copy = PLUGIN / "scripts" / "agent.py", hub / ".standup" / "agent.py"
    if not copy.exists() or copy.read_bytes() != source.read_bytes():
        copy.write_bytes(source.read_bytes())


def skill_path():
    return Path.home() / ".claude" / "skills" / "standup-task" / "SKILL.md"


def install(hub):
    """Write the personal skill every repo session uses, unless the file there is not ours."""
    path = skill_path()
    if path.exists() and MARK not in path.read_text(encoding="utf-8"):
        raise ValueError(f"{path} exists and Standup did not write it. Move it first.")
    refresh(hub)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = SKILL.read_text(encoding="utf-8").replace("{{COMMAND}}", command(hub))
    path.write_text(f"{text.rstrip()}\n\n{MARK}{hub.as_posix()} -->\n", encoding="utf-8", newline="\n")
    return {"skill": str(path)}


def repo_for(hub, row, wanted):
    repos, warnings = standup.registered_repos(hub)
    names = {name.casefold(): (name, location) for name, location, _ in repos}
    wanted = wanted or (row.get("metadata") or {}).get("repo")
    if not wanted:
        raise ValueError(f"Say which repo with --repo. Known repos: {', '.join(n for n, _ in names.values()) or 'none'}")
    if wanted.casefold() not in names:
        raise ValueError(f"No repo named {wanted!r}. {warnings[0] if warnings else standup.RECHECK}")
    name, location = names[wanted.casefold()]
    path = (hub / location).resolve()
    if not (path / ".git").exists():
        raise ValueError(f"{path} is not a Git checkout")
    return name, path


def settings(hub):
    """Let the session report without a prompt, and make it ask before it pushes."""
    run = command(hub)
    shells = ("Bash", "PowerShell")
    return {"permissions": {
        "allow": [f"{shell}({form} *)" for shell in shells for form in (run, run.replace('"', ""))],
        "ask": [f"{shell}(git push{end})" for shell in shells for end in ("", " *")],
    }}


ENDED = ("done", "completed", "failed", "stopped", "cancelled", "error")


def launch(hub, path, *args):
    """Start a background session and return what Claude Code said and the session's ID, if it can be found."""
    rules = hub / ".standup" / "agent-settings.json"
    rules.write_text(json.dumps(settings(hub), indent=2), encoding="utf-8")
    done = standup.run(path, "claude", "--bg", "--settings", str(rules), *args, timeout=90)
    if done.returncode:
        raise ValueError(f"Could not start a session in {path}: {done.stderr.strip() or done.stdout.strip()}")
    said = done.stdout.strip()
    try:
        found = next((k for k, s in standup.claude_sessions(hub).items() if s["id"] and s["id"] in said), None)
    except (OSError, ValueError, TypeError, subprocess.TimeoutExpired):
        found = None
    return said, found


def link(hub, key, session, folder):
    """Record the session before it says anything, so nobody starts a second one meanwhile."""
    standup.run(hub, "bd", "comments", "add", key, f"Agent started ({session}): {folder}")


def start(hub, target, repo=None, words="", again=False):
    rows = standup.issues(hub, "list")
    key = standup.resolve(rows, target)
    row = rows[key]
    if "wait" in standup.strings(row, "labels"):
        raise ValueError(f"{key} is a wait. Name the task it holds up.")
    # On Windows `claude` can be a .cmd file, which breaks on newlines and double quotes.
    words = " ".join(words.split()).replace('"', "'")
    log = [e for e in standup.entries(row) if e["kind"] == "agent"]
    sessions = standup.claude_sessions(hub) if log else {}
    latest = next((e["session"] for e in reversed(log) if e["session"] in sessions), None)
    if latest and not again:
        session = sessions[latest]
        if session["state"] not in ENDED:
            state = standup.agent_state(row, sessions) or {"state": "open"}
            return {"task": row["title"], "already": state,
                    "open_with": f"claude attach {session['id']}" if session["id"] else "Open it in its own terminal"}
        folder = Path(session["cwd"] or "")
        if session["kind"] == "background" and folder.is_absolute() and folder.is_dir():
            said, found = launch(hub, folder, "--resume", latest, words or f"Continue with task {key}.")
            link(hub, key, found or latest, folder)
            return {"task": row["title"], "resumed": said}
    if log and log[-1]["session"].startswith("starting-") and not again:
        state = standup.agent_state(row, sessions)
        if state and state["state"] == "working":
            return {"task": row["title"], "already": state, "open_with": "It was just started. Look in agent view."}
    if not skill_path().exists():
        raise ValueError("The standup-task skill is not installed. Ask to install it: standup.py install")
    name, path = repo_for(hub, row, repo)
    refresh(hub)
    slug = re.sub(r"[^a-z0-9]+", "-", row["title"].lower())[:32].strip("-")
    tries = len({e["session"] for e in log})
    tree = f"{key}-{slug}".strip("-") + (f"-{tries + 1}" if tries else "")
    title = f"{key} {row['title']}"[:80].replace('"', "'")
    said, found = launch(hub, path, "--worktree", tree, "--name", title,
                         f"Use the standup-task skill to pick up task {key}, then do it. {words}".strip())
    link(hub, key, found or f"starting-{tree}", path)
    if (row.get("metadata") or {}).get("repo") != name:
        standup.bd(hub, "update", key, "--metadata", json.dumps({"repo": name}))
    return {"task": row["title"], "repo": name, "worktree": tree, "started": said}
