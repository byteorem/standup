# /// script
# requires-python = ">=3.9"
# ///
"""Connect a Claude Code session in a repo to a task in a Standup hub.

The hub keeps a copy of this file in `.standup/` and runs from there, so the path a
session is told stays the same when the plugin updates. It can read a task, link this
session to it, add a report, and add a backlog item. It changes nothing else.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HUB = Path(__file__).resolve().parent.parent


def bd(*args):
    executable = shutil.which("bd")
    if executable is None:
        raise ValueError("bd was not found on PATH")
    # A repo can point bd at its own store. This always uses the hub's.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BEADS_", "BD_"))}
    env["BEADS_DIR"] = str(HUB / ".beads")
    done = subprocess.run([os.path.abspath(executable), *args], cwd=HUB, env=env, capture_output=True, text=True,
                          encoding="utf-8", timeout=60)
    if done.returncode:
        raise ValueError(done.stderr.strip() or done.stdout.strip() or f"bd {args[0]} failed")
    return done.stdout


def session():
    found = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not found:
        raise ValueError("Run this from a Claude Code session")
    return found


def open_beads():
    return json.loads(bd("list", "--include-comments", "--limit", "0", "--json"))


def find(rows, wanted):
    text = wanted.strip().lower()
    tasks = [r for r in rows if "wait" not in (r.get("labels") or [])]
    for matches in ([r for r in tasks if r["id"].lower() == text], [r for r in tasks if r["title"].lower() == text],
                    [r for r in tasks if text and text in r["title"].lower()]):
        if len(matches) == 1:
            return matches[0]
        if matches:
            raise ValueError("Several tasks match: " + ", ".join(f"{r['id']} ({r['title']})" for r in matches[:10]))
    raise ValueError(f"No open task matches {wanted!r}")


def linked(rows, wanted=None):
    """The task named, or the one this session is already linked to."""
    if wanted:
        return find(rows, wanted)
    mark = f"({session()}):"
    mine = [r for r in rows if any(mark in (c.get("text") or "") for c in r.get("comments") or [])]
    if not mine:
        raise ValueError("This session has no task yet. Pick one up first, or name the task with --task.")
    return max(mine, key=lambda r: max(c["created_at"] for c in r["comments"] if mark in c["text"]))


EARLIER = "Earlier text:"


def entry_line(row, entry):
    """One entry. The longer text a task had before it was shortened is only pointed at."""
    day, text = entry["created_at"][:10], entry["text"]
    if not text.startswith(EARLIER):
        return f"- {day} {text}"
    command = f'uv run --script "{Path(__file__).resolve().as_posix()}" earlier {row["id"]}'
    return f"- {day} Longer text it had before, {len(text):,} characters. Only if something is missing here: {command}"


def describe(rows, row):
    by_id = {r["id"]: r for r in rows}
    lines = [f"# {row['title']} ({row['id']})"]
    if row.get("parent") in by_id:
        parent = by_id[row["parent"]]
        # What all steps share is written down there and not on each step.
        lines += [f"Part of: {parent['title']}", parent.get("description") or "", parent.get("notes") or ""]
    lines += [row.get("description") or "", row.get("notes") or ""]
    held = [by_id[d["depends_on_id"]]["title"] for d in row.get("dependencies") or []
            if d.get("type") == "blocks" and d["depends_on_id"] in by_id]
    if held:
        lines.append("Held up by: " + "; ".join(held))
    steps = [r["title"] for r in rows if r.get("parent") == row["id"]]
    if steps:
        lines.append("Open steps:\n" + "\n".join(f"- {s}" for s in steps))
    refs = [label for label in row.get("labels") or [] if ":" in label]
    if refs:
        lines.append("References: " + ", ".join(refs))
    history = sorted(row.get("comments") or [], key=lambda c: c["created_at"])
    if history:
        lines.append("History:\n" + "\n".join(entry_line(row, c) for c in history[-15:]))
    return "\n\n".join(line for line in lines if line)


def pickup(args):
    rows = open_beads()
    row = find(rows, args.task)
    # The hub links a session it starts. Only one that says so itself is new here.
    if not any(f"({session()}):" in (c.get("text") or "") for c in row.get("comments") or []):
        bd("comments", "add", row["id"], f"Agent started ({session()}): {Path.cwd()}")
    if "backlog" in (row.get("labels") or []):
        bd("label", "remove", row["id"], "backlog")
    bd("update", row["id"], "--status", "in_progress")
    return describe(rows, row)


def earlier(args):
    row = find(open_beads(), args.task)
    texts = [c["text"] for c in row.get("comments") or [] if c["text"].startswith(EARLIER)]
    return "\n\n".join(texts) or f"{row['title']} has no earlier text."


def report(args):
    row = linked(open_beads(), args.task)
    bd("comments", "add", row["id"], f"Agent {args.kind} ({session()}): {args.text}")
    return f"Reported on {row['title']}."


def backlog(args):
    command = ["create", args.title, "-l", "backlog", "--silent"]
    if args.repo:
        command += ["--metadata", json.dumps({"repo": args.repo})]
    if args.why:
        command += ["--description", args.why]
    made = bd(*command).strip().splitlines()[-1]
    bd("update", made, "--status", "deferred")
    return f"Added to the backlog as {made}."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    pick = commands.add_parser("pickup", help="link this session to a task and print what is known about it")
    pick.add_argument("task", help="ID or title")
    pick.set_defaults(run=pickup)
    before = commands.add_parser("earlier", help="print the longer text a task had before it was shortened")
    before.add_argument("task", help="ID or title")
    before.set_defaults(run=earlier)
    tell = commands.add_parser("report", help="add a report to the task")
    tell.add_argument("kind", choices=["ready", "stuck", "done"])
    tell.add_argument("text")
    tell.add_argument("--task", help="ID or title, when it is not this session's task")
    tell.set_defaults(run=report)
    later = commands.add_parser("backlog", help="save something worth doing later")
    later.add_argument("title")
    later.add_argument("--repo", help="the repo's name")
    later.add_argument("--why", help="what was seen, and where")
    later.set_defaults(run=backlog)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        print(args.run(args))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"standup: {exc}")


if __name__ == "__main__":
    main()
