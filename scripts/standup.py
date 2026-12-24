# /// script
# requires-python = ">=3.9"
# ///
"""Read a Standup hub and settle what its scans found."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True  # The plugin's folder is not ours to fill.
sys.path.insert(0, str(Path(__file__).resolve().parent))


def instant(value):
    if not isinstance(value, str):
        raise TypeError(f"Expected timestamp, got {value!r}")
    dt = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    if dt.tzinfo is None:
        raise ValueError(f"Missing timezone in {value!r}")
    return dt.astimezone(timezone.utc)


def utc(dt):
    return dt.isoformat().replace("+00:00", "Z")


def read_times(path):
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ValueError(f"{path} is not valid JSON ({exc}). Fix or delete it, then run again.") from exc
    if not isinstance(data, dict):
        raise TypeError(f"{path} must hold a JSON object. Fix or delete it, then run again.")
    return {key: utc(instant(value)) for key, value in data.items()}


def write_times(path, data):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as tmp:
        json.dump(data, tmp, indent=2, sort_keys=True)
        tmp.write("\n")
    Path(tmp.name).replace(path)


def saved_scans(hub):
    """When each channel was last read completely."""
    return read_times(hub / ".standup" / "last-scan.json")


def save_scans(hub, times):
    write_times(hub / ".standup" / "last-scan.json", {**saved_scans(hub), **times})


def run(hub, name, *args, timeout=None, env=None):
    # Windows finds only .exe files by bare name, so a .cmd shim needs its full path.
    executable = shutil.which(name)
    if executable is None:
        raise FileNotFoundError(f"{name} was not found on PATH")
    return subprocess.run(
        [os.path.abspath(executable), *args],
        check=False,
        cwd=hub,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout,
        env=env,
    )


def bd(hub, *args, **options):
    result = run(hub, "bd", *args, "--json", **options)
    name = "bd " + " ".join(args)
    if result.returncode:
        raise ValueError(f"{name} failed: {result.stderr.strip() or result.stdout.strip()}")
    return json_rows(result.stdout, name)


def json_rows(output, name):
    try:
        rows = json.loads(output)
    except ValueError as exc:
        raise ValueError(f"{name} returned invalid JSON: {exc}") from exc
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError(f"{name} expected a JSON array of objects")
    return rows


def strings(row, key):
    values = row.get(key, [])
    if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
        raise ValueError(f"Expected strings in {key} for {row['id']}")
    return values


def issues(hub, command, *extra):
    result = {}
    # Comments come with the list, because one process for each bead is slow.
    # `bd blocked` has no limit to lift.
    flags = {"list": ("--include-comments", "--limit", "0"), "blocked": ()}
    for row in bd(hub, command, *extra, *flags.get(command, ("--limit", "0"))):
        for key in ("id", "title", "status"):
            if not isinstance(row.get(key), str) or not row[key]:
                raise ValueError(f"bd {command} returned an invalid {key}")
        if row["id"] in result:
            raise ValueError(f"bd {command} returned duplicate ID {row['id']}")
        if command == "list":
            instant(row["created_at"])
            if not isinstance(row.get("dependencies", []), list):
                raise ValueError(f"Expected dependencies array for {row['id']}")
        if command == "blocked" and "blocked_by" not in row:
            raise ValueError(f"Missing blocked_by for {row['id']}")
        result[row["id"]] = row
    return result


def remote_warnings(hub):
    warnings = []
    git = run(hub, "git", "remote")
    if git.returncode:
        warnings.append("Could not check Git remotes")
    elif git.stdout.strip():
        warnings.append("Git remote configured")
    remotes = bd(hub, "dolt", "remote", "list")
    if any(not isinstance(remote.get("name"), str) for remote in remotes):
        raise ValueError("Expected named Dolt remotes")
    if remotes:
        warnings.append("Dolt remote configured")
    return warnings


def summary(row):
    fields = ("id", "title", "status", "priority", "created_at", "due_at", "defer_until", "parent")
    item = {key: row[key] for key in fields if key in row}
    item["refs"] = [label for label in strings(row, "labels") if ":" in label]
    return item


ENTRY = re.compile(
    r"(?:News at (?P<at>\S+?):?"
    r"|(?P<state>State):"
    r"|Agent (?P<agent>started|ready|stuck|done) \((?P<session>[^)\s]+)\):"
    r"|Update sent to (?P<place>[^:\n]+):"
    r"|(?P<earlier>Earlier text):"
    r"|(?P<retracted>Retracted):?)\s+(?P<text>.*)",
    re.DOTALL,
)
FINDING = re.compile(r"\s*\[(f\d+(?:\.\d+)?)\]\s*$")


def entries(row):
    """A bead's comments by kind, oldest first, without news the user undid."""
    result = []
    undone = set()
    for comment in row.get("comments") or []:
        text = (comment.get("text") or "").strip()
        tag = FINDING.search(text)
        entry = {"kind": "note", "created_at": utc(instant(comment["created_at"])),
                 "text": FINDING.sub("", text)}
        match = ENTRY.fullmatch(text)
        if match:
            found = match.groupdict()
            entry["text"] = FINDING.sub("", found["text"]).strip()
            if found["retracted"]:
                if tag:
                    undone.add(tag[1])
                continue
            if found["at"]:
                try:
                    entry.update(kind="news", at=utc(instant(found["at"])))
                except ValueError:
                    entry["text"] = text
            elif found["state"]:
                entry["kind"] = "state"
            elif found["earlier"]:
                entry["kind"] = "earlier"
            elif found["agent"]:
                entry.update(kind="agent", report=found["agent"], session=found["session"])
            else:
                entry.update(kind="update", place=found["place"].strip())
        if tag:
            entry["finding"] = tag[1]
        result.append(entry)
    result.sort(key=lambda e: e["created_at"])
    return [e for e in result if e.get("finding") not in undone]


def last(items, kind):
    return next((e for e in reversed(items) if e["kind"] == kind), None)


def ref_item(key, rows):
    return {"id": key, "title": rows[key]["title"]} if key in rows else {"id": key, "title": key}


def wait_summary(hub, row, dependents, rows, today):
    created = instant(row["created_at"])
    activity = instant(row["updated_at"])
    # A comment need not change updated_at.
    for entry in entries(row):
        activity = max(activity, instant(entry["created_at"]))
    due = instant(row["due_at"]).astimezone().date() if row.get("due_at") else None
    return dict(
        summary(row),
        blocks=[ref_item(dep_id, rows) for dep_id in dependents],
        last_activity=utc(activity),
        age_days=(today - created.astimezone().date()).days,
        quiet_days=(today - activity.astimezone().date()).days,
        overdue=due is not None and due < today,
    )


def relationships(rows, blocked):
    blockers = defaultdict(list)
    dependents = defaultdict(list)
    children = defaultdict(list)
    for key, row in rows.items():
        if row.get("parent") in rows:
            children[row["parent"]].append(key)
        for dep in row.get("dependencies", []):
            if not isinstance(dep, dict) or not all(
                isinstance(dep.get(field), str) for field in ("depends_on_id", "type")
            ):
                raise ValueError(f"Invalid dependency for {key}")
            target = dep["depends_on_id"]
            if dep["type"] == "blocks" and target in rows:
                blockers[key].append(target)
                dependents[target].append(key)
        # Includes inherited blocks, which have no direct edge in list.
        if key in blocked:
            for target in strings(blocked[key], "blocked_by"):
                if target not in blockers[key]:
                    blockers[key].append(target)
    return blockers, dependents, children


def direct_deferral(row, now):
    if row.get("defer_until"):
        return True, instant(row["defer_until"]) > now
    return row["status"] == "deferred", row["status"] == "deferred"


# A scan shows the lead this much of a task's description, and as much of its notes.
TEXT_LIMIT = 1200


def shorten(hub, target, description=None, notes=None):
    """Replace a task's description or notes, after saving the old text in its history."""
    if description is None and notes is None:
        raise ValueError("Give the new --description, --notes or both")
    if description is not None and not description.strip():
        raise ValueError("The description can't be empty")
    rows = issues(hub, "list")
    key = resolve(rows, target)
    new = {name: text for name, text in (("description", description), ("notes", notes)) if text is not None}
    old = {name: rows[key][name] for name in new if (rows[key].get(name) or "").strip()}
    with tempfile.TemporaryDirectory(prefix="standup-") as folder:
        # Through a file, because a long text does not fit on a Windows command line.
        def give(name, text):
            path = Path(folder) / name
            path.write_text(text, encoding="utf-8", newline="\n")
            return str(path)

        def change(*args):
            done = run(hub, "bd", *args)
            if done.returncode:
                raise ValueError(f"bd {args[0]} failed: {done.stderr.strip() or done.stdout.strip()}")

        if old:
            saved = "\n\n".join(f"{name.capitalize()}:\n{text}" for name, text in old.items())
            change("comments", "add", key, "-f", give("old", f"Earlier text: {saved}"))
        if description is not None:
            change("update", key, "--body-file", give("description", description))
        if notes is not None:
            change("update", key, *(["--notes", notes, "--force"] if notes.strip() else ["--clear-notes"]))
    return {"id": key, "title": rows[key]["title"], "saved": sorted(old),
            "characters": {name: [len(old.get(name, "")), len(text)] for name, text in new.items()}}


def check(hub):
    rows = issues(hub, "list")
    blocked = issues(hub, "blocked")
    now = datetime.now(timezone.utc)
    today = now.astimezone().date()
    _, dependents, _ = relationships(rows, blocked)

    wait_ids = {key for key, row in rows.items() if "wait" in strings(row, "labels")}
    direct_blocks = defaultdict(list)
    for key, row in rows.items():
        for dep in row.get("dependencies", []):
            target = dep["depends_on_id"]
            if dep["type"] == "blocks" and target in rows:
                direct_blocks[key].append(target)

    unblocked_waits = []
    orphaned_waits = []
    deferred_waits = []
    wait_on_wait = []
    unreferenced_replies = []
    long_texts = []
    ref_owners = defaultdict(list)

    for key, row in rows.items():
        labels = strings(row, "labels")
        item = summary(row)
        for ref in item["refs"]:
            ref_owners[ref].append(key)
        characters = sum(len(row.get(field) or "") for field in ("description", "notes"))
        if characters > TEXT_LIMIT:
            long_texts.append(dict(ref_item(key, rows), characters=characters))

        if key in wait_ids:
            live_task_dependents = [d for d in dependents[key] if d not in wait_ids]
            if not live_task_dependents:
                orphaned_waits.append(item)
            has_defer, active_defer = direct_deferral(row, now)
            if has_defer:
                deferred_waits.append(dict(item, active=active_defer))
            elif row["status"] != "blocked":
                unblocked_waits.append(item)
            for target in direct_blocks[key]:
                if target in wait_ids:
                    wait_on_wait.append(
                        {"wait": ref_item(key, rows), "depends_on": ref_item(target, rows)}
                    )

        if "reply" in labels and not item["refs"]:
            unreferenced_replies.append(item)

    duplicate_references = [
        {"reference": ref, "beads": [ref_item(k, rows) for k in owners]}
        for ref, owners in sorted(ref_owners.items())
        if len(owners) > 1
    ]

    return {
        "today": today.isoformat(),
        "open_count": len(rows),
        "wait_count": len(wait_ids),
        "unblocked_waits": unblocked_waits,
        "orphaned_waits": orphaned_waits,
        "deferred_waits": deferred_waits,
        "wait_on_wait": wait_on_wait,
        "duplicate_references": duplicate_references,
        "unreferenced_replies": unreferenced_replies,
        "long_texts": long_texts,
        "warnings": remote_warnings(hub),
    }


STARTING = timedelta(minutes=10)


def agent_state(row, sessions):
    """What the agent on a task needs, from its reports and the session list.

    `sessions` maps a session ID to its row in `claude agents --json`, or is None when unknown.
    """
    log = entries(row)
    mine = [e for e in log if e["kind"] == "agent"]
    if not mine:
        return None
    latest = mine[-1]
    session = (sessions or {}).get(latest["session"])
    result = {"session": latest["session"], "since": latest["created_at"]}
    where = next((e for e in reversed(mine) if e["report"] == "started"), None)
    if where:
        result["folder"] = where["text"]
    state = (session or {}).get("state")
    answer = last(log, "state")
    answered = answer is not None and answer["created_at"] >= latest["created_at"]
    if session and (session.get("waitingFor") or state in ("blocked", "waiting")):
        return dict(result, state="asking", text=str(session.get("waitingFor") or "an answer"))
    if state in ("working", "busy"):
        return dict(result, state="working")
    if answered:
        return None
    if latest["report"] != "started":
        return dict(result, state=latest["report"], text=latest["text"])
    if latest["session"].startswith("starting-"):
        # The hub could not learn the ID of a session it started. It links itself once it is running.
        age = datetime.now(timezone.utc) - instant(latest["created_at"])
        return dict(result, state="working" if age < STARTING else "silent")
    if session and state not in ("done", "completed", "failed", "stopped", "cancelled", "error"):
        return dict(result, state="open")
    return None if sessions is None else dict(result, state="silent")


def agent_states(hub, rows):
    linked = [k for k, r in rows.items() if any(e["kind"] == "agent" for e in entries(r))]
    if not linked:
        return {}, []
    warnings = []
    try:
        sessions = claude_sessions(hub)
    except (OSError, ValueError, TypeError, subprocess.TimeoutExpired) as exc:
        sessions = None
        warnings.append(f"Could not list agent sessions: {brief(exc)}")
    found = {key: agent_state(rows[key], sessions) for key in linked}
    return {k: v for k, v in found.items() if v}, warnings


def open_findings(hub):
    path = hub / ".standup" / "findings.json"
    if not path.exists():
        return 0
    return sum(item["state"] == "open" for item in json.loads(path.read_text(encoding="utf-8"))["items"])


def quiet_days(row, today):
    seen = [instant(row["updated_at"])] + [instant(e["created_at"]) for e in entries(row)]
    return (today - max(seen).astimezone().date()).days


def overdue(item, today):
    return bool(item.get("due_at")) and instant(item["due_at"]).astimezone().date() < today


def status(hub, include_deferred):
    rows = issues(hub, "list")
    ready = issues(hub, "ready")
    blocked = issues(hub, "blocked")
    now = datetime.now(timezone.utc)
    today = now.astimezone().date()
    blockers, dependents, children = relationships(rows, blocked)

    def directly_deferred(key):
        row = rows[key]
        if row.get("defer_until"):
            return instant(row["defer_until"]) > now
        return row["status"] == "deferred"

    def is_deferred(key):
        seen = set()
        cur = key
        while cur in rows and cur not in seen:
            seen.add(cur)
            if directly_deferred(cur):
                return True
            cur = rows[cur].get("parent")
        return False

    agents, agent_warnings = agent_states(hub, rows)
    waits = {
        key: wait_summary(hub, row, dependents[key], rows, today)
        for key, row in rows.items()
        if "wait" in strings(row, "labels")
    }
    result = {
        "today": today.isoformat(),
        "replies": [],
        "overdue_waits": [w for w in waits.values() if w["overdue"]],
        "stuck": [],
        "actionable": [],
        "orphaned_waits": [w for w in waits.values() if not w["blocks"]],
        "watching": [],
        "backlog": [],
        "deferred_count": 0,
        "review_count": open_findings(hub),
        "warnings": remote_warnings(hub) + agent_warnings,
    }
    if include_deferred:
        result["deferred"] = []
    for key, row in rows.items():
        if key in waits:
            continue
        item = summary(row)
        if row.get("parent") in rows:
            item["parent_title"] = rows[row["parent"]]["title"]
        visible_children = [c for c in children[key] if not is_deferred(c)]
        if visible_children:
            item["subtasks"] = visible_children
        item["waits"] = [waits[b] for b in blockers[key] if b in waits]
        item["blocked_by"] = [ref_item(b, rows) for b in blockers[key] if b not in waits]
        labels = strings(row, "labels")
        reply = "reply" in labels
        item["quiet_days"] = quiet_days(row, today)
        item["overdue"] = overdue(row, today)
        if (row.get("metadata") or {}).get("repo"):
            item["repo"] = row["metadata"]["repo"]
        if key in agents:
            item["agent"] = agents[key]
        if "backlog" in labels:
            result["backlog"].append(item)
        elif is_deferred(key):
            result["deferred_count"] += 1
            if include_deferred:
                result["deferred"].append(dict(item, reply=reply))
        elif "watch" in labels:
            result["watching"].append(item)
        elif reply:
            result["replies"].append(item)
        elif blockers[key] or key in blocked or row["status"] == "blocked":
            result["stuck"].append(item)
        elif visible_children:
            result.setdefault("parents", []).append(item)
        elif not children[key] and (key in ready or row["status"] == "in_progress"):
            result["actionable"].append(item)
        elif children[key]:
            # Parent whose only open subtasks are deferred; omit empty heading.
            continue
        else:
            result.setdefault("other", []).append(item)
            result["warnings"].append(f"Unclassified open task {key} (status {row['status']})")
    return result


def resolve(rows, target):
    query = target.strip()
    if not query:
        raise ValueError("Provide a task ID or title to inspect.")
    if query in rows:
        return query
    lower = query.lower()
    exact_ci = [k for k in rows if k.lower() == lower]
    if len(exact_ci) == 1:
        return exact_ci[0]
    # A whole title names its task, even a closed one, before part of another does.
    whole = [k for k in rows if rows[k]["title"].lower() == lower]
    whole = [k for k in whole if rows[k]["status"] != "closed"] or whole
    if len(whole) == 1:
        return whole[0]

    def title_matches(pool):
        return [k for k in pool if lower in rows[k]["title"].lower()]

    open_tasks = [
        k
        for k, r in rows.items()
        if r["status"] != "closed" and "wait" not in strings(r, "labels")
    ]
    open_all = [k for k, r in rows.items() if r["status"] != "closed"]
    for pool in (open_tasks, open_all, list(rows)):
        matches = title_matches(pool)
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            choices = ", ".join(
                f"{k} ({rows[k]['title']}, {rows[k]['status']})" for k in matches[:10]
            )
            raise ValueError(f"Multiple tasks match {target!r}: {choices}. Pass an ID.")
    raise ValueError(f"No task matches {target!r}. Run status to see open tasks.")


def show(hub, target, snapshot=None):
    """One task with its steps, waits and history.

    A snapshot gives the rows, the blocked ones and the agent states when many are shown at once.
    """
    rows, blocked, agents = snapshot or (issues(hub, "list", "--all"), issues(hub, "blocked"), None)
    now = datetime.now(timezone.utc)
    today = now.astimezone().date()

    root_id = resolve(rows, target)

    direct_blockers = defaultdict(list)
    direct_dependents = defaultdict(list)
    children = defaultdict(list)
    for key, row in rows.items():
        if row.get("parent") in rows:
            children[row["parent"]].append(key)
        for dep in row.get("dependencies", []):
            if not isinstance(dep, dict) or not all(
                isinstance(dep.get(field), str) for field in ("depends_on_id", "type")
            ):
                raise ValueError(f"Invalid dependency for {key}")
            dep_target = dep["depends_on_id"]
            if dep["type"] == "blocks" and dep_target in rows:
                direct_blockers[key].append(dep_target)
                direct_dependents[dep_target].append(key)

    for key in children:
        children[key].sort(key=lambda k: rows[k]["created_at"])

    wait_ids = {k for k, r in rows.items() if "wait" in strings(r, "labels")}

    def is_deferred(key):
        seen = set()
        cur = key
        while cur in rows and cur not in seen:
            seen.add(cur)
            _, active = direct_deferral(rows[cur], now)
            if active:
                return True
            cur = rows[cur].get("parent")
        return False

    def link_item(key):
        if key in rows:
            return {"id": key, "title": rows[key]["title"], "status": rows[key]["status"]}
        return {"id": key, "title": key, "status": "unknown"}

    wait_cache = {}

    def wait_detail(key):
        if key in wait_cache:
            return wait_cache[key]
        row = rows[key]
        item = summary(row)
        for field in ("description", "notes", "closed_at", "close_reason"):
            if row.get(field):
                item[field] = row[field]
        item["blocks"] = [link_item(dep_id) for dep_id in direct_dependents[key]]
        comments = entries(row)
        if comments:
            item["comments"] = comments
        if row["status"] != "closed":
            created = instant(row["created_at"])
            activity = instant(row["updated_at"])
            for c in comments:
                activity = max(activity, instant(c["created_at"]))
            due = instant(row["due_at"]).astimezone().date() if row.get("due_at") else None
            item["last_activity"] = utc(activity)
            item["age_days"] = (today - created.astimezone().date()).days
            item["quiet_days"] = (today - activity.astimezone().date()).days
            item["overdue"] = due is not None and due < today
        else:
            item["overdue"] = False
        wait_cache[key] = item
        return item

    seen_waits = set()
    counts = {
        "open_subtasks": 0,
        "deferred_subtasks": 0,
        "closed_subtasks": 0,
        "open_waits": 0,
        "overdue_waits": 0,
        "resolved_waits": 0,
    }

    def build_node(key, visited):
        row = rows[key]
        labels = strings(row, "labels")
        node = visited[key] = summary(row)
        for field in ("description", "notes", "closed_at", "close_reason"):
            if row.get(field):
                node[field] = row[field]
        if is_deferred(key):
            node["deferred"] = True
        if "reply" in labels:
            node["reply"] = True
        if "wait" in labels:
            node["wait"] = True
        comments = entries(row)
        if comments:
            node["comments"] = comments
        if (row.get("metadata") or {}).get("repo"):
            node["repo"] = row["metadata"]["repo"]
        for label in ("watch", "backlog"):
            if label in labels:
                node[label] = True

        node_waits = []
        node_blocked_by = []
        for b in direct_blockers[key]:
            if b in wait_ids:
                w = wait_detail(b)
                node_waits.append(w)
                if b not in seen_waits:
                    seen_waits.add(b)
                    if rows[b]["status"] == "closed":
                        counts["resolved_waits"] += 1
                    else:
                        counts["open_waits"] += 1
                        if w["overdue"]:
                            counts["overdue_waits"] += 1
            else:
                node_blocked_by.append(link_item(b))
        node["waits"] = node_waits
        node["blocked_by"] = node_blocked_by
        node["blocks"] = [link_item(d) for d in direct_dependents[key] if d not in wait_ids]

        subtasks = []
        for child_id in children[key]:
            if child_id in visited:
                continue
            if rows[child_id]["status"] == "closed":
                counts["closed_subtasks"] += 1
            elif is_deferred(child_id):
                counts["deferred_subtasks"] += 1
            else:
                counts["open_subtasks"] += 1
            subtasks.append(build_node(child_id, visited))
        node["subtasks"] = subtasks
        return node

    ancestors = []
    cur = rows[root_id].get("parent")
    seen_anc = {root_id}
    while cur in rows and cur not in seen_anc:
        seen_anc.add(cur)
        ancestors.append(link_item(cur))
        cur = rows[cur].get("parent")
    ancestors.reverse()

    inherited_blockers = []
    if root_id in blocked:
        direct_set = set(direct_blockers[root_id])
        for b in strings(blocked[root_id], "blocked_by"):
            if b not in direct_set:
                inherited_blockers.append(wait_detail(b) if b in wait_ids else link_item(b))

    nodes = {}
    task = build_node(root_id, nodes)
    agent_warnings = []
    if agents is None:
        agents, agent_warnings = agent_states(
            hub, {k: rows[k] for k in nodes if k == root_id or rows[k]["status"] != "closed"})
    for key, node in nodes.items():
        if key in agents:
            node["agent"] = agents[key]
    result = {
        "today": today.isoformat(),
        "task": task,
        "counts": counts,
        "warnings": [] if snapshot else remote_warnings(hub) + agent_warnings,
    }
    if root_id in agents:
        result["agent"] = agents[root_id]
    if ancestors:
        result["ancestors"] = ancestors
    if inherited_blockers:
        result["inherited_blockers"] = inherited_blockers
    return result


def _fmt_date(value):
    if not value:
        return None
    dt = instant(value).astimezone()
    return dt.strftime("%b %d").replace(" 0", " ")


def _fmt_age(n):
    return "since today" if n == 0 else ("1 day" if n == 1 else f"{n} days")


def _fmt_entry(entry):
    day = _fmt_date(entry.get("at") or entry["created_at"])
    text = entry["text"]
    if entry["kind"] == "agent":
        text = f"Agent started in {text}" if entry["report"] == "started" else f"Agent {entry['report']}: {text}"
    elif entry["kind"] == "update":
        text = f"Update sent to {entry['place']}: {text}"
    elif entry["kind"] == "earlier":
        text = f"Earlier text, {len(text):,} characters"
    return f"{day}: {text}"


def _strip_waiting(title):
    return title[11:] if title.lower().startswith("waiting on ") else title


def _quoted(items):
    """Task titles inside a sentence. Without the quotes, "holds up Open the firewall" reads like a mistake."""
    return ", ".join(f"\u201c{i['title']}\u201d" for i in items)


def _fmt_wait_inline(wait, lead=""):
    """Who or what is awaited and for how long, without the words "waiting on"."""
    age = _fmt_age(wait["age_days"])
    bits = [_strip_waiting(wait["title"]), lead + (age if age.startswith("since") else f"for {age}")]
    if wait.get("due_at"):
        due = _fmt_date(wait["due_at"])
        bits.append(f"overdue since {due}" if wait.get("overdue") else f"expected {due}")
    return ", ".join(bits)


def _fmt_task_line(item, show_ids=False, suffix=None):
    title = f"`{item['id']}` {item['title']}" if show_ids else item["title"]
    bits = []
    if item.get("status") == "in_progress":
        bits.append("in progress")
    if item.get("due_at"):
        bits.append(f"due {_fmt_date(item['due_at'])}")
    if item.get("defer_until") and item.get("deferred", False):
        bits.append(f"until {_fmt_date(item['defer_until'])}")
    if suffix:
        bits.append(suffix)
    if show_ids and item.get("refs"):
        bits.append(", ".join(f"`{r}`" for r in item["refs"]))
    return f"- {title} — {', '.join(bits)}" if bits else f"- {title}"


STALE_DAYS = 14
SOON_DAYS = 3
AGENT_NEEDS = {
    "asking": "its agent is waiting for {text}",
    "ready": "ready for you to review: {text}",
    "stuck": "its agent is stuck: {text}",
    "done": "its agent says it is done: {text}",
    "silent": "its agent stopped without a report",
}


def overview(data):
    """Sort a status into what needs the user, what they can do, and what they wait for."""
    today = datetime.fromisoformat(data["today"]).date()
    groups = {"needs_you": [], "can_work_on": [], "waiting": [], "later": [], "watching": []}
    placed = set()

    def put(group, item, *why):
        if item["id"] in placed:
            return
        placed.add(item["id"])
        details = [w for w in why if w]
        if item.get("parent_title"):
            details.append(f"part of \u201c{item['parent_title']}\u201d")
        groups[group].append({"id": item["id"], "title": item["title"], "why": details,
                              "refs": item.get("refs", []), "parent": item.get("parent")})

    def rank(item):
        return (item.get("priority", 2), item.get("due_at") or "9999", item.get("created_at", ""))

    def soon_first(item):
        due = instant(item["due_at"]).astimezone().date() if item.get("due_at") else None
        if due and (due - today).days <= SOON_DAYS:
            return (0, due.isoformat(), *rank(item))
        return (1, "", *rank(item))

    tasks = [t for g in ("replies", "actionable", "stuck", "parents", "watching", "other") for t in data.get(g, [])]
    tasks.sort(key=rank)
    for item in tasks:
        agent = item.get("agent") or {}
        if agent.get("state") in AGENT_NEEDS:
            put("needs_you", item, AGENT_NEEDS[agent["state"]].format(text=brief(agent.get("text", ""))))
        elif item.get("overdue"):
            put("needs_you", item, f"overdue, due {_fmt_date(item['due_at'])}")
    for item in sorted(data["replies"], key=rank):
        put("needs_you", item, "someone is waiting for your reply")
    for wait in data["overdue_waits"]:
        blocked = _quoted(wait.get("blocks", []))
        groups["needs_you"].append({
            "id": wait["id"], "title": f"Chase {_strip_waiting(wait['title'])}", "refs": wait.get("refs", []),
            "why": [f"it was expected {_fmt_date(wait['due_at'])}" + (f" and is holding up {blocked}" if blocked else "")],
            "parent": None})
    for item in sorted(data["actionable"] + data.get("other", []), key=soon_first):
        working = (item.get("agent") or {}).get("state") == "working"
        put("can_work_on", item,
            "an agent is working on it" if working else "in progress" if item["status"] == "in_progress" else None,
            f"due {_fmt_date(item['due_at'])}" if item.get("due_at") else None, item.get("repo"))
    stuck = {item["id"] for item in data["stuck"]}
    for item in sorted(data["stuck"], key=rank):
        if item.get("waits") and all(w["overdue"] for w in item["waits"]):
            continue  # Each wait is already under "Needs you", with what it holds up.
        elif item.get("waits"):
            put("waiting", item, *(_fmt_wait_inline(w, "waiting ") for w in item["waits"]))
        elif item.get("blocked_by") and all(
            b["id"] == item.get("parent") and b["id"] in stuck for b in item["blocked_by"]
        ):
            continue  # The parent's own line already says what holds this up.
        else:
            after = _quoted(item.get("blocked_by", []))
            put("later", item, f"after {after}" if after else "blocked")
    for wait in data.get("orphaned_waits", []):
        groups["waiting"].append({"id": wait["id"], "title": wait["title"], "refs": wait.get("refs", []),
                                  "why": ["holds up nothing open"], "parent": None})
    for item in data.get("watching", []):
        days = item.get("quiet_days", 0)
        put("watching", item, f"nothing new for {_fmt_age(days)}" if days else None)
    waits = {w["id"]: w for i in data["stuck"] + data["replies"] for w in i.get("waits", [])}
    groups["stale"] = [
        {"id": i["id"], "title": i["title"], "quiet_days": i["quiet_days"]}
        for i in [*tasks, *waits.values()]
        if i.get("quiet_days", 0) >= STALE_DAYS
    ]
    groups["today"] = today.isoformat()
    return groups


HEADINGS = (("needs_you", "Needs you"), ("can_work_on", "Can work on"), ("waiting", "Waiting on others"),
            ("later", "Later steps"), ("watching", "Just watching"))


def format_status_md(data, show_ids=False):
    groups = overview(data)
    sections = []
    if data.get("warnings"):
        sections.append("\n".join(["**Warnings**"] + [f"- {w}" for w in data["warnings"]]))
    for key, heading in HEADINGS:
        if not groups[key]:
            continue
        lines = [f"**{heading}**"]
        for item in groups[key]:
            title = f"`{item['id']}` {item['title']}" if show_ids else item["title"]
            why = item["why"] + ([", ".join(f"`{r}`" for r in item["refs"])] if show_ids and item["refs"] else [])
            lines.append(f"- {title}" + (f" — {' · '.join(why)}" if why else ""))
        sections.append("\n".join(lines))
    for key, heading in (("deferred", "Deferred"),):
        if data.get(key):
            lines = [f"**{heading}**"]
            for item in data[key]:
                until = _fmt_date(item.get("defer_until"))
                lines.append(_fmt_task_line(item, show_ids=show_ids, suffix=f"until {until}" if until else "deferred"))
            sections.append("\n".join(lines))
    tail = []
    if data.get("review_count"):
        tail.append(f"{_count(data['review_count'], 'thing')} from the last scan to look at.")
    if groups["stale"]:
        tail.append(f"{_count(len(groups['stale']), 'item')} with no movement for {STALE_DAYS} days or more.")
    if not sections:
        hidden = data.get("deferred_count", 0)
        text = f"Nothing to do right now. {_count(hidden, 'deferred task')} hidden." if hidden else "Nothing open in the hub."
        return "\n\n".join([text, *tail])
    if tail:
        sections.append("\n".join(tail))
    return "\n\n".join(sections)


def format_backlog_md(data, show_ids=False):
    if not data["backlog"]:
        return "The backlog is empty."
    by_repo = defaultdict(list)
    for item in data["backlog"]:
        by_repo[item.get("repo") or "No repo"].append(item)
    return "\n\n".join(
        "\n".join([f"**{repo}**"] + [_fmt_task_line(i, show_ids=show_ids) for i in items])
        for repo, items in sorted(by_repo.items())
    )


def _count(n, noun):
    return f"{n} {noun}" + ("" if n == 1 else "s")


HISTORY_SHOWN = 8


def _open(items):
    return [i for i in items if i["status"] != "closed"]


def _tree_lines(nodes, show_ids, depth=0):
    lines = []
    pad = "    " * depth
    for node in nodes:
        waits, after = _open(node.get("waits", [])), _open(node.get("blocked_by", []))
        done = node["status"] == "closed"
        mark = "✓" if done else "…" if waits else "●" if node["status"] == "in_progress" else "○"
        lines.append(f"{pad}{mark} " + (f"{node['id']} " if show_ids else "") + node["title"])
        notes = []
        if done:
            notes += [node["close_reason"]] if node.get("close_reason") else []
        else:
            notes += [f"waiting on {_fmt_wait_inline(w)}" for w in waits]
            notes += ["after " + ", ".join(b["title"] for b in after)] if after else []
            if node.get("deferred"):
                until = _fmt_date(node.get("defer_until"))
                notes.append(f"deferred until {until}" if until else "deferred")
            if node.get("due_at"):
                notes.append(f"due {_fmt_date(node['due_at'])}")
        lines += [f"{pad}    {brief(note)}" for note in notes]
        lines += _tree_lines(node.get("subtasks", []), show_ids, depth + 1)
    return lines


AGENT_NEXT = {
    "ready": "review the agent's work on {title}",
    "done": "review the agent's work on {title}",
    "asking": "help the agent on {title}",
    "stuck": "help the agent on {title}",
    "silent": "check on the agent on {title}",
}


def next_step(data):
    """What the user can do next, or what everything is waiting for. None when that is only the task itself."""
    root = data["task"]
    waiting, working = [], []

    def agent_needs(node):
        text = AGENT_NEXT.get((node.get("agent") or {}).get("state"))
        return text and text.format(title=_quoted([node]))

    def find(node):
        if node["status"] == "closed" or node.get("deferred"):
            return None
        if node.get("wait"):
            waiting.append(_strip_waiting(node["title"]))
            return None
        if agent_needs(node):
            return agent_needs(node)
        waits, after = _open(node.get("waits", [])), _open(node.get("blocked_by", []))
        waiting.extend(_strip_waiting(w["title"]) for w in waits)
        if waits or after:
            return None
        children = _open(node.get("subtasks", []))
        if children:
            return next((step for step in map(find, children) if step), None)
        if node is root:
            return None
        if (node.get("agent") or {}).get("state") == "working":
            working.append(node)
            return None
        return node["title"]

    if root["status"] == "closed" or root.get("wait"):
        return None
    if data.get("inherited_blockers") and not agent_needs(root):
        return "nothing until " + ", ".join(_strip_waiting(b["title"]) for b in data["inherited_blockers"])
    step = find(root)
    if step:
        return step
    if waiting:
        return "nothing until you hear from " + ", ".join(dict.fromkeys(waiting))
    return f"nothing until the agent finishes {_quoted(working)}" if working else None


def format_show_md(data, show_ids=False):
    task, counts = data["task"], data["counts"]
    sections = []
    if data.get("warnings"):
        sections.append("\n".join(["**Warnings**"] + [f"- {w}" for w in data["warnings"]]))

    head = []
    if data.get("ancestors"):
        head.append(f"*{' › '.join(a['title'] for a in data['ancestors'])}*")
    head.append(f"### `{task['id']}` {task['title']}" if show_ids else f"### {task['title']}")
    bits = [task["status"].replace("_", " ").capitalize()]
    if task.get("due_at"):
        bits.append(f"due {_fmt_date(task['due_at'])}")
    total = counts["open_subtasks"] + counts["deferred_subtasks"] + counts["closed_subtasks"]
    if total:
        bits.append(f"{counts['closed_subtasks']} of {total} subtasks done")
    if counts["open_waits"]:
        late = f", {counts['overdue_waits']} overdue" if counts["overdue_waits"] else ""
        bits.append(_count(counts["open_waits"], "open wait") + late)
    if task.get("repo"):
        bits.append(f"repo {task['repo']}")
    if show_ids and task.get("refs"):
        bits.append(", ".join(f"`{r}`" for r in task["refs"]))
    head.append(" · ".join(bits))
    sections.append("\n".join(head))
    for text in (task.get("description"), task.get("notes")):
        if text:
            sections.append(text)
    if task.get("close_reason"):
        sections.append(f"Closed: {task['close_reason']}")

    log = task.get("comments", [])
    state = last(log, "state")
    if state:
        sections.append(f"**Where it stands** ({_fmt_date(state['created_at'])})\n{state['text']}")
    agent = data.get("agent")
    if agent:
        words = {"working": "An agent is working on it", "open": "An agent session is open"}
        text = words.get(agent["state"]) or AGENT_NEEDS[agent["state"]].format(text=agent.get("text", ""))
        sections.append(f"**Agent**\n{text[0].upper()}{text[1:]}\nSession `{agent['session']}`")

    if task.get("subtasks"):
        sections.append("\n".join(["**Steps**", "```", *_tree_lines(task["subtasks"], show_ids), "```"]))

    lines, seen = [], set()

    def collect(node):
        for wait in node.get("waits", []):
            if wait["id"] in seen:
                continue
            seen.add(wait["id"])
            title = _strip_waiting(wait["title"])
            title = f"`{wait['id']}` {title}" if show_ids else title
            if wait["status"] == "closed":
                lines.append(f"- Resolved: {title}" + (f" — {wait['close_reason']}" if wait.get("close_reason") else ""))
                continue
            meta = []
            if wait.get("due_at"):
                meta.append(f"{'overdue, ' if wait['overdue'] else ''}expected {_fmt_date(wait['due_at'])}")
            meta.append(_fmt_age(wait["age_days"]))
            if wait["quiet_days"] > 0:
                meta.append(f"quiet {_fmt_age(wait['quiet_days'])}")
            if node is not task:
                meta.append(f"for {node['title']}")
            if show_ids and wait.get("refs"):
                meta.append(", ".join(f"`{r}`" for r in wait["refs"]))
            lines.append(f"- {title} — {', '.join(meta)}")
            lines.extend(f"  - {text}" for text in [wait.get("notes")] if text)
            lines.extend(f"  - {_fmt_entry(e)}" for e in wait.get("comments", []))
        for child in node.get("subtasks", []):
            collect(child)

    collect(task)
    lines += [f"- After {b['title']}" for b in _open(task.get("blocked_by", []))]
    lines += [f"- Holding up {b['title']}" for b in _open(task.get("blocks", []))]
    lines += [f"- Its parent is held up by {b['title']}" for b in data.get("inherited_blockers", [])]
    if lines:
        sections.append("\n".join(["**Waiting on**", *lines]))

    history = [e for e in log if e is not state]
    if history:
        shown = history[-HISTORY_SHOWN:]
        more = len(history) - len(shown)
        sections.append("\n".join(["**History**"] + ([f"- {more} earlier"] if more else [])
                                  + [f"- {_fmt_entry(e)}" for e in shown]))
    step = next_step(data)
    if step:
        sections.append(f"**Next for you:** {step}")
    return "\n\n".join(sections)


TOOL_TIMEOUT = 15
RECHECK = "Run /standup:add-channel to re-check repos."


def registered_repos(hub):
    try:
        lines = (hub / "channels/repos.md").read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return [], [f"No repos channel. {RECHECK}"]

    def cells(line):
        return [s.strip().strip("`") for s in line.strip().strip("|").split("|")]

    rows = []
    warnings = []
    found = False
    for index, line in enumerate(lines[:-1]):
        if cells(line) != ["Repo", "Path", "Purpose"]:
            continue
        separator = cells(lines[index + 1])
        if len(separator) != 3 or not all(re.fullmatch(":?-+:?", s) for s in separator):
            continue
        found = True
        for number, row in enumerate(lines[index + 2:], index + 3):
            if "|" not in row:
                break
            fields = cells(row)
            if len(fields) != 3 or not fields[0]:
                warnings.append(f"Invalid repo row on line {number}. {RECHECK}")
            else:
                rows.append(fields)
    if not found:
        warnings.append(f"No repo table in channels/repos.md. Prose entries need upgrading. {RECHECK}")
    elif not rows:
        warnings.append(f"No registered repos. {RECHECK}")
    return rows, warnings


def brief(value):
    line = " ".join(str(value).split())
    return line if len(line) <= 160 else line[:159] + "…"


def repo_store(path, hub):
    """Give a function that runs bd on a repo's own store, never on another it might inherit."""
    store = path / ".beads"
    if not store.is_dir():
        return None
    if store.resolve() != store or (store / "redirect").exists() or store.samefile(hub / ".beads"):
        raise ValueError(f"{path} shares or redirects its Beads store")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BEADS_", "BD_"))}
    env["BEADS_DIR"] = str(store)

    def call(*args):
        return bd(path, *args, env=env, timeout=60)

    call.env = env
    return call


def claude_sessions(hub):
    """Every Claude Code session on this machine by session ID."""
    result = run(hub, "claude", "agents", "--json", "--all", timeout=TOOL_TIMEOUT)
    if result.returncode:
        raise ValueError(result.stderr.strip() or f"claude agents exited {result.returncode}")
    return {
        row["sessionId"]: {
            "state": row.get("state") or row.get("status"), "waitingFor": row.get("waitingFor"),
            "id": row.get("id"), "name": row.get("name"), "cwd": row.get("cwd"), "kind": row.get("kind"),
        }
        for row in json_rows(result.stdout, "claude agents") if row.get("sessionId")
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--hub", type=Path, default=Path(os.getenv("CLAUDE_PROJECT_DIR") or Path.cwd())
    )
    commands = parser.add_subparsers(dest="command", required=True)
    status_cmd = commands.add_parser("status")
    status_cmd.add_argument("--include-deferred", action="store_true")
    status_cmd.add_argument("--markdown", action="store_true")
    status_cmd.add_argument("--ids", action="store_true")
    status_cmd.add_argument("--backlog", action="store_true", help="show the backlog instead")
    show_cmd = commands.add_parser("show")
    show_cmd.add_argument("target")
    show_cmd.add_argument("--markdown", action="store_true")
    show_cmd.add_argument("--ids", action="store_true")
    show_cmd.add_argument("--earlier", action="store_true", help="show the longer text it had before it was shortened")
    commands.add_parser("check")
    shorten_cmd = commands.add_parser("shorten", help="replace a task's text and keep the old one in its history")
    shorten_cmd.add_argument("target")
    shorten_cmd.add_argument("--description")
    shorten_cmd.add_argument("--notes", help="empty to clear them")
    work_cmd = commands.add_parser("work", help="start an agent on a task in a repo")
    work_cmd.add_argument("target")
    work_cmd.add_argument("--repo")
    work_cmd.add_argument("--words", default="", help="what the user asked for, in their words")
    work_cmd.add_argument("--again", action="store_true", help="start another even though one is open")
    move_cmd = commands.add_parser("move", help="fold the open beads of connected repos into the hub")
    move_cmd.add_argument("--apply", action="store_true", help="move them, once the user has agreed to the list")
    for flag, text in (("--skip", "leave these repo beads where they are"), ("--backlog", "move these to the backlog"),
                       ("--tasks", "move these as tasks, not backlog")):
        move_cmd.add_argument(flag, nargs="*", default=[], metavar="ID", help=text)
    page_cmd = commands.add_parser("page", help="write the overview page")
    page_cmd.add_argument("--open", action="store_true", help="and open it in the browser")
    commands.add_parser("install", help="install the personal skill that repo sessions use")
    listed = commands.add_parser("findings", help="list what still needs the user's answer")
    listed.add_argument("--settled", action="store_true", help="list what was filed or answered lately, to undo one")
    settle_cmd = commands.add_parser("settle", help="carry out the user's answer to a finding")
    settle_cmd.add_argument("finding")
    answer = settle_cmd.add_mutually_exclusive_group(required=True)
    answer.add_argument("--task", help="add it to this task or wait as news")
    answer.add_argument("--new", help="create a task with this title")
    answer.add_argument("--close", help="close its task or wait with this outcome")
    answer.add_argument("--done", action="store_true", help="the user is handling it now")
    answer.add_argument("--drop", action="store_true", help="the user doesn't want it")
    settle_cmd.add_argument("--label", choices=["reply", "watch"], help="with --new")
    settle_cmd.add_argument("--parent", help="with --new")
    commands.add_parser("undo", help="reverse what a finding changed").add_argument("finding")
    args = parser.parse_args()
    hub = args.hub.resolve()
    state = hub / ".standup"
    if not (hub / ".beads").is_dir() or not (state / "hub.json").is_file():
        parser.error(f"{hub} is not a Standup hub")
    # Windows pipes default to a legacy code page.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        if args.command == "status":
            data = status(hub, args.include_deferred)
            data["overview"] = overview(data)
            if args.markdown:
                view = format_backlog_md if args.backlog else format_status_md
                print(view(data, show_ids=args.ids))
                return
        elif args.command == "show":
            data = show(hub, args.target)
            if args.earlier:
                texts = [e for e in data["task"].get("comments", []) if e["kind"] == "earlier"]
                print("\n\n".join(f"**{_fmt_date(e['created_at'])}**\n{e['text']}" for e in texts) or "No earlier text.")
                return
            if args.markdown:
                print(format_show_md(data, show_ids=args.ids))
                return
        elif args.command == "check":
            data = check(hub)
        elif args.command == "shorten":
            data = shorten(hub, args.target, args.description, args.notes)
        elif args.command == "move":
            import move

            choices = {"skip": args.skip, "backlog": args.backlog, "tasks": args.tasks}
            data = (move.apply if args.apply else move.plan)(hub, **choices)
        elif args.command == "page":
            import page

            path = page.write(hub)
            if args.open:
                import webbrowser

                webbrowser.open(path.as_uri())
            data = {"page": str(path)}
        elif args.command in ("work", "install"):
            import work

            if args.command == "install":
                data = work.install(hub)
            else:
                data = work.start(hub, args.target, args.repo, args.words, args.again)
        else:
            import findings

            if args.command == "findings":
                data = findings.settled(hub) if args.settled else findings.waiting(hub)
            elif args.command == "undo":
                data = findings.undo(hub, args.finding)
            else:
                options = {k: getattr(args, k) for k in ("task", "new", "close", "done", "drop", "label", "parent")}
                data = findings.settle(hub, args.finding, **options)
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"standup {args.command} failed: {exc}")
    print(json.dumps(data, separators=(",", ":")))


if __name__ == "__main__":
    main()
