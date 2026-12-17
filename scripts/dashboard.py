# /// script
# requires-python = ">=3.10"
# ///
"""Create or refresh a dedicated, one-way Obsidian view of a Standup hub."""

import argparse
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
import standup  # noqa: E402
from dashboard_views import Views  # noqa: E402

ASSETS = Path(__file__).resolve().parents[1] / "skills/dashboard/assets"
MODEL = "claude-haiku-5-5"
HELPER = Path(__file__).with_name("summarize.py").resolve()
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")


def read_store(folder):
    store = folder / ".beads"
    if not store.is_dir() or store.resolve() != store or (store / "redirect").exists():
        raise ValueError(f"Expected a local Beads store in {folder}")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BD_", "BEADS_"))}
    env["BEADS_DIR"] = str(store)

    def read(*args):
        return standup.bd(folder, "--readonly", "--sandbox", *args, env=env, timeout=60)

    return read


def snapshot(hub):
    read = read_store(hub)
    rows = {}
    seen = set()
    for r in read("list", "--all", "--limit", "0"):
        key = r["id"]
        if not ID.fullmatch(key) or key.lower() in seen or key.endswith("."):
            raise ValueError(f"Duplicate or unsupported bead ID: {key}")
        seen.add(key.lower())
        if r.get("comment_count") or r.get("comments_omitted"):
            r["comments"] = read("comments", key)
        rows[key] = r
    ready = {r["id"] for r in read("ready", "--limit", "0")}
    blocked = {r["id"] for r in read("blocked")}
    return Views(dict(sorted(rows.items())), ready, blocked, datetime.now(timezone.utc))


def repo_context(hub, rows, warnings):
    labels = {label for r in rows.values() for label in r.get("labels", [])}
    context = {}
    repos, issues = standup.registered_repos(hub)
    if (hub / "channels/repos.md").exists():
        warnings.extend(issues)
    for name, location, _ in repos:
        keys = {label.split(":", 1)[1] for label in labels if label.startswith(name + ":")}
        if not keys:
            continue
        if any(name + ":" + key in context for key in keys):
            raise ValueError(f"Duplicate repo name: {name}")
        try:
            path = (hub / location).resolve()
            if not location or path == hub:
                raise ValueError("Invalid repo path")
            read = read_store(path)
            for item in read("list", "--all", "--limit", "0"):
                if item["id"] in keys:
                    if item.get("comment_count"):
                        item["comments"] = read("comments", item["id"])
                    context[name + ":" + item["id"]] = item
        except (ValueError, OSError, subprocess.TimeoutExpired):
            warnings.append(f"Could not read repo {name}")
        for key in keys:
            ref = name + ":" + key
            if ref not in context:
                warnings.append(f"Unavailable repo task: {ref}")
                context[ref] = None
    return context


def generate(jobs, cwd):
    # SDK and its dependencies are optional on a cache hit or offline refresh.
    with subprocess.Popen(
        ["uv", "run", "--script", str(HELPER)],
        cwd=cwd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    ) as process:
        output, _ = process.communicate(json.dumps(jobs))
    return dict(json.loads(line) for line in output.splitlines() if line.strip())


def evidence(row):
    fields = (
        "title",
        "description",
        "status",
        "notes",
        "parent",
        "labels",
        "due_at",
        "defer_until",
        "design",
        "acceptance_criteria",
        "close_reason",
    )
    result = {k: row[k] for k in fields if row.get(k)}
    result["depends_on"] = sorted(
        edge["depends_on_id"] for edge in row.get("dependencies", []) if edge["type"] == "blocks"
    )
    result["comments"] = [{k: c.get(k) for k in ("created_at", "text")} for c in row.get("comments", [])]
    return result


def summaries(view, context, state, warnings):
    cache_path = state / "dashboard-summaries.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    used, jobs, hashes = {}, {}, {}
    version = HELPER.read_bytes()
    for key in view.cards:
        sources = view.sources(key)
        linked = {
            label: context[label]
            for r in sources.values()
            for label in r.get("labels", [])
            if label in context
        }
        if None in linked.values():
            continue
        if (
            len(sources) == 1
            and not linked
            and not any(
                sources[key].get(f) for f in ("comments", "notes", "acceptance_criteria", "design")
            )
        ):
            continue
        job = {
            "model": MODEL,
            "tree": {
                "root": key,
                "records": {k: evidence(r) for k, r in sources.items()},
                "repo_tasks": {k: evidence(r) for k, r in linked.items()},
            },
        }
        digest = hashlib.sha256(version + json.dumps(job, sort_keys=True).encode()).hexdigest()
        hashes[key] = digest
        if cache.get(key, {}).get("hash") == digest:
            used[key] = cache[key]
        else:
            jobs[key] = job
    if jobs:
        try:
            results = generate(jobs, state)
        except (OSError, ValueError):
            results = {}
        for key in jobs:
            result = results.get(key, {})
            if result.get("summary"):
                used[key] = dict(result, hash=hashes[key], at=standup.utc(datetime.now(timezone.utc)))
            else:
                warnings.append(f"{key}: summary unavailable, showing recorded text")
    if cache != used:
        standup.write_times(cache_path, used)
    return used


def layout(first):
    def sidebar():
        return {
            "id": secrets.token_hex(8),
            "type": "split",
            "direction": "horizontal",
            "children": [],
            "collapsed": True,
            "width": 250,
        }

    def leaf(kind, file, pinned=False):
        state = {"file": file}
        if kind == "markdown":
            state.update(mode="preview", source=False)
        return {
            "id": secrets.token_hex(8),
            "type": "leaf",
            "pinned": pinned,
            "state": {"type": kind, "pinned": pinned, "state": state, "title": Path(file).stem},
        }

    def group(width, *tabs):
        return {"id": secrets.token_hex(8), "type": "tabs", "dimension": width, "children": tabs}

    left = group(46, leaf("bases", "My work.base", True), leaf("markdown", "Beads.md", True))
    right = group(54, leaf("markdown", first))
    return {
        "main": {
            "id": secrets.token_hex(8),
            "type": "split",
            "direction": "vertical",
            "children": [left, right],
        },
        "left": sidebar(),
        "right": sidebar(),
        "active": right["children"][0]["id"],
        "lastOpenFiles": [],
    }


def settings(first):
    workspace = layout(first)
    return {
        "app.json": {
            "showInlineTitle": False,
            "propertiesInDocument": "hidden",
            "defaultViewMode": "preview",
        },
        "appearance.json": {
            "theme": "obsidian",
            "enabledCssSnippets": ["standup"],
            "baseFontSize": 17,
            "accentColor": "#a68af4",
        },
        "core-plugins.json": {
            "bases": True,
            "workspaces": True,
            "command-palette": True,
            "file-explorer": True,
            "global-search": True,
        },
        "workspace.json": workspace,
        "workspaces.json": {"workspaces": {"Standup": workspace}, "active": "Standup"},
        "hotkeys.json": {"workspaces:load": [{"modifiers": ["Mod", "Shift"], "key": "D"}]},
        "plugins/homepage/data.json": {
            "version": 5,
            "separateMobile": False,
            "homepages": {
                "Main Homepage": {
                    "kind": "Workspace",
                    "value": "Standup",
                    "openOnStartup": True,
                    "commands": [],
                }
            },
        },
    }


def destination(vault, name):
    path = vault / name
    if not path.is_relative_to(vault) or path.resolve() != path:
        raise ValueError(f"Unsafe dashboard path: {name}")
    return path


def publish(vault, config, pages):
    owned = set(config["files"])
    for name in pages:
        if destination(vault, name).exists() and name not in owned:
            raise ValueError(f"Unmanaged file at {name}")
    # Retire only previously generated pages, outside Obsidian's note index.
    for name in owned - pages.keys():
        if not re.fullmatch(r"(Tasks|Records)/[A-Za-z0-9_.-]+\.md", name):
            continue
        path = destination(vault, name)
        if path.is_file():
            archive = destination(vault, f".obsidian/retired/{secrets.token_hex(8)}-{path.name}")
            archive.parent.mkdir(parents=True, exist_ok=True)
            path.rename(archive)
    for name, text in pages.items():
        path = destination(vault, name)
        data = text.encode("utf-8")
        if not path.exists() or path.read_bytes() != data:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = destination(vault, f".obsidian/{secrets.token_hex(12)}.tmp")
            tmp.write_bytes(data)
            tmp.replace(path)
    config["files"] = sorted(pages)


def update(hub, action, target=None):
    state = hub / ".standup"
    if not (state / "hub.json").is_file():
        raise ValueError("Run in a finished Standup hub")
    config_path = state / "dashboard.json"
    config = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else None
    if not config and action != "setup":
        raise ValueError("Run /standup:dashboard setup first")
    vault = target or (Path(config["vault"]) if config else hub.with_name(hub.name + " Dashboard"))
    vault = vault.absolute()
    if vault.resolve() != vault or vault.is_relative_to(hub) or hub.is_relative_to(vault):
        raise ValueError("Choose a separate local vault outside the hub")
    marker = destination(vault, ".obsidian/standup.json")
    fresh = not vault.exists() or not any(vault.iterdir())
    if config and str(vault) != config["vault"]:
        raise ValueError("This hub already has a dashboard at " + config["vault"])
    if not fresh and (not config or not marker.is_file() or marker.read_text() != config["id"]):
        raise ValueError("Choose an empty directory. This vault is not managed by this hub.")
    if fresh and action != "setup":
        raise ValueError("Vault missing. Run /standup:dashboard setup to recreate it.")
    warnings = []
    view = snapshot(hub)
    context = repo_context(hub, view.rows, warnings)
    view.context = context
    if fresh:
        config = {"id": secrets.token_hex(16), "vault": str(vault), "files": []}
        marker.parent.mkdir(parents=True)
        marker.write_text(config["id"])
        first = "Overview.md"
        for name, data in settings(first).items():
            path = marker.parent / name
            path.parent.mkdir(parents=True, exist_ok=True)
            standup.write_times(path, data)
        standup.write_times(config_path, config)
    cached = summaries(view, context, state, warnings)
    pages = view.pages(cached)
    pages["Overview.md"] = (
        "# Standup\n\nSelect a card or open the Beads tab to inspect the task tree."
        f"\n\nMy work · {len(view.cards)}　 /　 Beads · {len(view.rows)}"
        f"\n\nLast read {view.now.astimezone():%Y-%m-%d %H:%M %Z}"
    )
    pages["My work.base"] = (ASSETS / "My work.base").read_text(encoding="utf-8")
    pages[".obsidian/snippets/standup.css"] = (ASSETS / "standup.css").read_text(encoding="utf-8")
    publish(vault, config, pages)
    config["refreshed"] = standup.utc(view.now)
    standup.write_times(config_path, config)
    return {
        "vault": str(vault),
        "tasks": len(view.cards),
        "records": len(view.rows),
        "summaries": len(cached),
        "warnings": warnings,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--hub", type=Path, default=Path(os.getenv("CLAUDE_PROJECT_DIR") or Path.cwd()))
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("setup").add_argument("--vault", type=Path)
    actions.add_parser("refresh")
    args = parser.parse_args()
    try:
        print(json.dumps(update(args.hub.resolve(), args.action, getattr(args, "vault", None))))
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        sys.exit(str(exc))
