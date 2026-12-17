# /// script
# requires-python = ">=3.9"
# ///
"""Read a Standup hub and keep its per-channel scan checkpoints."""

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

MAX_SCAN_AGE = timedelta(hours=6)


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


def scan(state, action, channel=None):
    saved_path = state / "last-scan.json"
    started_path = state / "scan-started.json"
    saved = read_times(saved_path)
    if action == "show":
        return saved
    if not channel.replace("-", "").replace("_", "").isalnum():
        raise ValueError("Use the channel file name without .md")
    started = read_times(started_path)
    now = datetime.now(timezone.utc)
    if action == "begin":
        started[channel] = utc(now)
        write_times(started_path, started)
        return {"channel": channel, "since": saved.get(channel), "started": started[channel]}

    if channel not in started:
        raise ValueError(f"No scan begun for {channel}")
    if not timedelta(0) <= now - instant(started[channel]) <= MAX_SCAN_AGE:
        raise ValueError(f"Stale or future scan start for {channel}. Begin and read again.")
    saved[channel] = started.pop(channel)
    write_times(saved_path, saved)
    write_times(started_path, started)
    return {"channel": channel, "saved": saved[channel]}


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
    # bd 1.4.0 lists all blocked beads and rejects --limit.
    if (
        result.returncode
        and args == ("blocked", "--limit", "0")
        and "unknown flag: --limit" in result.stderr
    ):
        return bd(hub, "blocked", **options)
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
    for row in bd(hub, command, *extra, "--limit", "0"):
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


def ref_item(key, rows):
    return {"id": key, "title": rows[key]["title"]} if key in rows else {"id": key, "title": key}


def wait_summary(hub, row, dependents, rows, today):
    created = instant(row["created_at"])
    activity = instant(row["updated_at"])
    # A comment need not change updated_at.
    if row.get("comment_count", 0):
        for comment in bd(hub, "comments", row["id"]):
            activity = max(activity, instant(comment["created_at"]))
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
    ref_owners = defaultdict(list)

    for key, row in rows.items():
        labels = strings(row, "labels")
        item = summary(row)
        for ref in item["refs"]:
            ref_owners[ref].append(key)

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
        "warnings": remote_warnings(hub),
    }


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
        "deferred_count": 0,
        "warnings": remote_warnings(hub),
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
        reply = "reply" in strings(row, "labels")
        if is_deferred(key):
            result["deferred_count"] += 1
            if include_deferred:
                result["deferred"].append(dict(item, reply=reply))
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


def show(hub, target):
    query = target.strip()
    if not query:
        raise ValueError("Provide a task ID or title to inspect.")

    rows = issues(hub, "list", "--all")
    blocked = issues(hub, "blocked")
    now = datetime.now(timezone.utc)
    today = now.astimezone().date()

    def resolve_target():
        if query in rows:
            return query
        lower = query.lower()
        exact_ci = [k for k in rows if k.lower() == lower]
        if len(exact_ci) == 1:
            return exact_ci[0]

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

    root_id = resolve_target()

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

    comment_cache = {}

    def bead_comments(key):
        if key not in comment_cache:
            row = rows[key]
            if row.get("comment_count", 0):
                comment_cache[key] = [
                    {
                        "created_at": utc(instant(c["created_at"])),
                        "text": c.get("text", ""),
                    }
                    for c in bd(hub, "comments", key)
                ]
            else:
                comment_cache[key] = []
        return comment_cache[key]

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
        comments = bead_comments(key)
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
        visited.add(key)
        row = rows[key]
        labels = strings(row, "labels")
        node = summary(row)
        for field in ("description", "notes", "closed_at", "close_reason"):
            if row.get(field):
                node[field] = row[field]
        if is_deferred(key):
            node["deferred"] = True
        if "reply" in labels:
            node["reply"] = True
        if "wait" in labels:
            node["wait"] = True
        comments = bead_comments(key)
        if comments:
            node["comments"] = comments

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

    task = build_node(root_id, set())
    result = {
        "today": today.isoformat(),
        "task": task,
        "counts": counts,
        "warnings": remote_warnings(hub),
    }
    if ancestors:
        result["ancestors"] = ancestors
    if inherited_blockers:
        result["inherited_blockers"] = inherited_blockers
    return result


NEWS_RE = re.compile(r"^News at (\d{4}-\d{2}-\d{2}T[^\s:]+(?::\d{2}){1,2}(?:Z|[+-]\d{2}:\d{2}))[:\s]+(.*)$", re.DOTALL)


def _fmt_date(value):
    if not value:
        return None
    dt = instant(value).astimezone()
    return dt.strftime("%b %d").replace(" 0", " ")


def _fmt_age(n):
    return "since today" if n == 0 else ("1 day" if n == 1 else f"{n} days")


def _fmt_comment(c):
    text = c.get("text", "").strip()
    m = NEWS_RE.match(text)
    if m:
        try:
            return f"{_fmt_date(m.group(1))}: {m.group(2).strip()}"
        except ValueError:
            pass
    return f"{_fmt_date(c['created_at'])}: {text}"


def _strip_waiting(title):
    return title[11:] if title.lower().startswith("waiting on ") else title


def _fmt_wait_inline(w, show_ids=False):
    label = f"`{w['id']}` {w['title']}" if show_ids else w["title"]
    meta = []
    if w["age_days"] > 0:
        meta.append(_fmt_age(w["age_days"]))
    if w.get("due_at"):
        due = _fmt_date(w["due_at"])
        meta.append(f"overdue, expected {due}" if w.get("overdue") else f"expected {due}")
    elif w["age_days"] == 0:
        meta.append("since today")
    return f"{label} ({', '.join(meta)})" if meta else label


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


def format_status_md(data, show_ids=False):
    sections = []
    if data.get("warnings"):
        sections.append("\n".join(["**Warnings**"] + [f"- {w}" for w in data["warnings"]]))

    if data["replies"]:
        lines = ["**Owed replies**"]
        for item in data["replies"]:
            lines.append(_fmt_task_line(item, show_ids=show_ids))
        sections.append("\n".join(lines))

    if data["overdue_waits"]:
        lines = ["**Overdue waits**"]
        for w in data["overdue_waits"]:
            blocks = ", ".join(b["title"] for b in w.get("blocks", []))
            label = f"`{w['id']}` {w['title']}" if show_ids else w["title"]
            due = _fmt_date(w.get("due_at"))
            meta = []
            if w["age_days"] > 0:
                meta.append(_fmt_age(w["age_days"]))
            if due:
                meta.append(f"expected {due}")
            line = f"- {label}"
            if meta:
                line += f" — {', '.join(meta)}"
            if blocks:
                line += f" (blocks {blocks})"
            lines.append(line)
        sections.append("\n".join(lines))

    parents_by_id = {p["id"]: p for p in data.get("parents", [])}

    def render_grouped(heading, items, suffix_fn=None):
        if not items:
            return
        lines = [f"**{heading}**"]
        by_parent = defaultdict(list)
        standalone = []
        for item in items:
            pid = item.get("parent")
            if pid and (pid in parents_by_id or item.get("parent_title")):
                by_parent[pid].append(item)
            else:
                standalone.append(item)
        for item in standalone:
            lines.append(_fmt_task_line(item, show_ids=show_ids, suffix=suffix_fn(item) if suffix_fn else None))
        for pid, group in by_parent.items():
            parent = parents_by_id.get(pid)
            ptitle = parent["title"] if parent else group[0].get("parent_title", pid)
            head = f"`{pid}` **{ptitle}**" if show_ids else f"**{ptitle}**"
            lines.append(f"- {head}")
            for item in sorted(group, key=lambda x: x["created_at"]):
                sub = _fmt_task_line(item, show_ids=show_ids, suffix=suffix_fn(item) if suffix_fn else None)
                lines.append(f"  {sub}")
        sections.append("\n".join(lines))

    render_grouped("Actionable", data["actionable"])

    def stuck_reason(item):
        reasons = [_fmt_wait_inline(w, show_ids=show_ids) for w in item.get("waits", [])]
        for b in item.get("blocked_by", []):
            reasons.append(f"waiting on {b['title']}")
        return "; ".join(reasons) if reasons else "blocked"

    render_grouped("Stuck", data["stuck"], suffix_fn=stuck_reason)

    if data.get("orphaned_waits"):
        lines = ["**Orphaned waits**"]
        for w in data["orphaned_waits"]:
            lines.append(f"- {_fmt_wait_inline(w, show_ids=show_ids)}")
        sections.append("\n".join(lines))

    if data.get("deferred"):
        lines = ["**Deferred**"]
        for item in data["deferred"]:
            until = _fmt_date(item.get("defer_until"))
            suffix = f"until {until}" if until else "deferred"
            lines.append(_fmt_task_line(item, show_ids=show_ids, suffix=suffix))
        sections.append("\n".join(lines))

    if not sections:
        return "Nothing open in the hub."
    return "\n\n".join(sections)


def format_show_md(data, show_ids=False):
    task = data["task"]
    counts = data["counts"]
    sections = []

    if data.get("warnings"):
        sections.append("\n".join(["**Warnings**"] + [f"- {w}" for w in data["warnings"]]))

    title = f"`{task['id']}` {task['title']}" if show_ids else task["title"]
    header_bits = [task["status"].replace("_", " ").capitalize()]
    if task.get("due_at"):
        header_bits.append(f"due {_fmt_date(task['due_at'])}")
    total_sub = counts["open_subtasks"] + counts["deferred_subtasks"] + counts["closed_subtasks"]
    if total_sub:
        header_bits.append(f"{counts['closed_subtasks']} of {total_sub} subtasks done")
    if counts["overdue_waits"]:
        header_bits.append(f"{counts['overdue_waits']} overdue wait" + ("s" if counts["overdue_waits"] != 1 else ""))
    elif counts["open_waits"]:
        header_bits.append(f"{counts['open_waits']} open wait" + ("s" if counts["open_waits"] != 1 else ""))

    head_lines = []
    if data.get("ancestors"):
        crumb = " › ".join(a["title"] for a in data["ancestors"])
        head_lines.append(f"*{crumb}*")
    head_lines.append(f"### {title}")
    head_lines.append(" · ".join(header_bits))
    if task.get("close_reason"):
        head_lines.append(f"Closed: {task['close_reason']}")
    if task.get("description"):
        head_lines.append(task["description"])
    if task.get("notes"):
        head_lines.append(task["notes"])
    if show_ids and task.get("refs"):
        head_lines.append("Refs: " + ", ".join(f"`{r}`" for r in task["refs"]))
    for c in task.get("comments", []):
        head_lines.append(_fmt_comment(c))
    sections.append("\n".join(head_lines))

    def render_tree(nodes, depth=0):
        out = []
        indent = "  " * depth
        for n in nodes:
            box = "[x]" if n["status"] == "closed" else "[ ]"
            ntitle = f"`{n['id']}` {n['title']}" if show_ids else n["title"]
            details = []
            if n["status"] == "closed":
                if n.get("close_reason"):
                    details.append(n["close_reason"])
            elif n.get("deferred"):
                until = _fmt_date(n.get("defer_until"))
                details.append(f"deferred until {until}" if until else "deferred")
            else:
                open_blockers = [b["title"] for b in n.get("blocked_by", []) if b["status"] != "closed"]
                open_node_waits = [w for w in n.get("waits", []) if w["status"] != "closed"]
                if open_blockers:
                    details.append("after " + ", ".join(open_blockers))
                elif open_node_waits:
                    details.append("waiting on " + ", ".join(_strip_waiting(w["title"]) for w in open_node_waits))
                elif n["status"] == "in_progress":
                    details.append("in progress")
                if n.get("due_at"):
                    details.append(f"due {_fmt_date(n['due_at'])}")
                if n.get("notes"):
                    details.append(n["notes"])
            line = f"{indent}- {box} {ntitle}"
            if details:
                line += f" — {', '.join(details)}"
            out.append(line)
            if n.get("subtasks"):
                out.extend(render_tree(n["subtasks"], depth + 1))
        return out

    if task.get("subtasks"):
        sections.append("\n".join(["**Subtasks**", *render_tree(task["subtasks"])]))

    open_waits = []
    resolved_waits = []
    seen_w = set()

    def collect_waits(node):
        for w in node.get("waits", []):
            if w["id"] not in seen_w:
                seen_w.add(w["id"])
                (resolved_waits if w["status"] == "closed" else open_waits).append((w, node["title"]))
        for sub in node.get("subtasks", []):
            collect_waits(sub)

    collect_waits(task)

    wait_lines = []
    for w, owner in open_waits:
        wlabel = f"`{w['id']}` {_strip_waiting(w['title'])}" if show_ids else _strip_waiting(w["title"])
        meta = []
        if w.get("overdue") and w.get("due_at"):
            meta.append(f"overdue, expected {_fmt_date(w['due_at'])}")
        elif w.get("due_at"):
            meta.append(f"expected {_fmt_date(w['due_at'])}")
        if w["age_days"] > 0:
            meta.append(_fmt_age(w["age_days"]))
        if w["quiet_days"] > 0:
            meta.append(f"quiet {_fmt_age(w['quiet_days'])}")
        if owner != task["title"]:
            meta.append(f"for {owner}")
        if show_ids and w.get("refs"):
            meta.append(", ".join(f"`{r}`" for r in w["refs"]))
        line = f"- {wlabel}" + (f" — {', '.join(meta)}" if meta else "")
        wait_lines.append(line)
        if w.get("notes"):
            wait_lines.append(f"  {w['notes']}")
        for c in w.get("comments", []):
            wait_lines.append(f"  {_fmt_comment(c)}")
    for w, owner in resolved_waits:
        wlabel = f"`{w['id']}` {_strip_waiting(w['title'])}" if show_ids else _strip_waiting(w["title"])
        reason = f" — {w['close_reason']}" if w.get("close_reason") else ""
        wait_lines.append(f"- Resolved: {wlabel}{reason}")
    for b in task.get("blocked_by", []):
        if b["status"] != "closed":
            wait_lines.append(f"- Blocked by {b['title']}")
    for b in task.get("blocks", []):
        if b["status"] != "closed":
            wait_lines.append(f"- Holding up {b['title']}")
    for ib in data.get("inherited_blockers", []):
        wait_lines.append(f"- Parent blocked by {ib['title']}")
    if wait_lines:
        sections.append("\n".join(["**Waiting on**", *wait_lines]))

    return "\n\n".join(sections)


REPO_TIMEOUT = 10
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


def source(fetch, *args):
    try:
        return fetch(*args)
    except subprocess.TimeoutExpired as exc:
        return {"error": f"Timed out after {exc.timeout}s"}
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        return {"error": brief(exc)}


def repo_output(directory, command, *args, env=None):
    result = run(directory, command, *args, timeout=REPO_TIMEOUT, env=env)
    if result.returncode:
        raise ValueError(result.stderr.strip() or f"{command} exited {result.returncode}")
    return result.stdout


def repo_git(path, detail):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

    def git(root, *args):
        return repo_output(path, "git", "--no-optional-locks", "-C", str(root), *args, env=env)

    def checkout(root):
        if not (root / ".git").exists():
            raise ValueError("Missing or inaccessible Git checkout")
        lines = git(root, "status", "--porcelain=v2", "--branch", "-unormal", "-z").split("\0")
        info = dict(line[2:].split(" ", 1) for line in lines if line.startswith("# "))
        return {
            "branch": info["branch.head"],
            "head": info["branch.oid"],
            "dirty": any(line and not line.startswith("# ") for line in lines),
        }

    if not (path / ".git").exists():
        raise ValueError("Not a Git checkout")
    main = checkout(path)
    trees = []
    listing = git(path, "worktree", "list", "--porcelain", "-z")
    for field in listing.split("\0"):
        if field.startswith("worktree "):
            root = Path(field[9:]).resolve()
            if root != path:
                trees.append(root)
    limit = 10 if detail else 2
    main["worktree_count"] = len(trees)
    main["worktrees"] = [
        dict(path=str(root), **source(checkout, root)) for root in trees[:limit]
    ]
    main["commits"] = []
    if main["head"] != "(initial)":
        log = git(path, "log", "-5" if detail else "-1", "--format=%h %s")
        main["commits"] = [brief(line) for line in log.splitlines()[:5 if detail else 1]]
    # Match sessions even in checkouts beyond the display limit.
    main["roots"] = trees
    return main


def repo_beads(path, hub, detail):
    store = path / ".beads"
    if not store.is_dir():
        return {"present": False}
    if (
        store.resolve() != store
        or ((hub / ".beads").exists() and store.samefile(hub / ".beads"))
        or (store / "redirect").exists()
    ):
        raise ValueError("Refusing a shared or redirected Beads store")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BEADS_", "BD_"))}
    env["BEADS_DIR"] = str(store)

    def read(command):
        return bd(path, "--readonly", "--sandbox", command, "--limit", "0",
                  env=env, timeout=REPO_TIMEOUT)

    opened = read("list")
    ready = read("ready")
    titles = {row["id"]: brief(row["title"]) for row in ready + opened}
    return {"present": True, "open": len(opened), "ready": len(ready),
            "titles": list(titles.values())[:5 if detail else 1]}


def claude_sessions(hub):
    output = repo_output(hub, "claude", "agents", "--json", "--all")
    sessions = []
    for row in json_rows(output, "claude agents"):
        kind = row.get("kind")
        if kind not in ("interactive", "background") or not row.get("cwd"):
            continue
        root = Path(row["cwd"])
        if not root.is_absolute():
            continue
        identity, state = ("id", "state") if kind == "background" else ("pid", "status")
        if row.get(identity) is None:
            continue
        sessions.append((root.resolve(), {
            "kind": kind, identity: row[identity], state: row.get(state) or "unknown",
            "startedAt": int(row.get("startedAt") or 0), "sessionId": row.get("sessionId"),
            "name": brief(row.get("name") or ""), "cwd": str(root),
        }))
    return sessions


def repo_sessions(sessions, roots, detail):
    if isinstance(sessions, dict) and "error" in sessions:
        return sessions
    current, finished = [], []
    seen = set()
    for session_root, row in sessions:
        if not any(session_root == root or session_root.is_relative_to(root) for root in roots):
            continue
        key = (row["kind"], row.get("id", row.get("pid")), row.get("sessionId"))
        if key in seen:
            continue
        seen.add(key)
        done = row.get("state") in ("done", "completed", "failed", "stopped", "cancelled", "error")
        (finished if done else current).append(row)

    def recent(rows, count):
        return sorted(rows, key=lambda row: (-row["startedAt"], str(row["sessionId"])))[:count]

    return {"current": len(current), "finished": len(finished),
            "items": recent(current, 10 if detail else 3) + recent(finished, 3 if detail else 0)}


def repo(hub, name=None):
    rows, warnings = registered_repos(hub)
    detail = name is not None
    if detail:
        rows = [row for row in rows if row[0].casefold() == name.strip().casefold()]
        if not rows:
            raise ValueError(f"No repo matches {name!r}. {RECHECK}")
    names = set()
    for label, _, _ in rows:
        if label.casefold() in names:
            raise ValueError(f"Ambiguous repo name {label!r}. {RECHECK}")
        names.add(label.casefold())

    repos = []
    sessions = None
    for label, location, purpose in rows:
        item = {"name": label, "purpose": brief(purpose), "path": location}
        repos.append(item)
        try:
            path = (hub / location).resolve()
            if not location or not path.is_dir():
                raise ValueError(f"Missing or inaccessible path {location!r}")
        except (OSError, ValueError, RuntimeError) as exc:
            item["error"] = brief(exc)
            continue
        item["path"] = str(path)
        if sessions is None:
            sessions = source(claude_sessions, hub)
        item["git"] = source(repo_git, path, detail)
        trees = item["git"].pop("roots", [])
        item["sessions"] = repo_sessions(sessions, [path, *trees], detail)
        item["beads"] = source(repo_beads, path, hub, detail)
    return {"repos": repos, "warnings": warnings}


def format_repo_md(data):
    sections = list(data["warnings"])

    def branch(tree):
        if "error" in tree:
            return tree["error"]
        label = tree["branch"]
        if tree["head"] == "(initial)":
            label += " (unborn)"
        elif label == "(detached)":
            label += " " + tree["head"][:8]
        return f"{label} · {'dirty' if tree['dirty'] else 'clean'}"

    for item in data["repos"]:
        lines = [f"### {brief(item['name'])} — {item['purpose']}"]
        if "error" in item:
            sections.append("\n".join(lines + [item["error"]]))
            continue
        git, sessions, beads = item["git"], item["sessions"], item["beads"]
        lines.append(f"- Git — {brief(branch(git))}")
        if "error" not in git:
            for tree in git["worktrees"]:
                lines.append(f"  - {brief(tree['path'])} — {brief(branch(tree))}")
            extra = git["worktree_count"] - len(git["worktrees"])
            if extra:
                lines.append(f"  - {extra} more worktrees")
            lines.extend(f"  - {commit}" for commit in git["commits"])
        if "error" in sessions:
            lines.append(f"- Claude — {sessions['error']}")
        else:
            lines.append(f"- Claude — {sessions['current']} current, {sessions['finished']} finished")
            for row in sessions["items"]:
                who = row["id"] if "id" in row else f"PID {row['pid']}"
                state = row.get("state") or row.get("status")
                lines.append(f"  - {brief(who)} · {brief(state)} · {row['name']}")
        if beads.get("present"):
            lines.append(f"- Beads — {beads['open']} open, {beads['ready']} ready")
            lines.extend(f"  - {title}" for title in beads["titles"])
        else:
            lines.append(f"- Beads — {beads.get('error', 'no store')}")
        sections.append("\n".join(lines))
    return "\n\n".join(sections)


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
    show_cmd = commands.add_parser("show")
    show_cmd.add_argument("target")
    show_cmd.add_argument("--markdown", action="store_true")
    show_cmd.add_argument("--ids", action="store_true")
    repo_cmd = commands.add_parser("repo")
    repo_cmd.add_argument("name", nargs="?")
    repo_cmd.add_argument("--hub", type=Path, default=argparse.SUPPRESS)
    repo_cmd.add_argument("--markdown", action="store_true")
    commands.add_parser("check")
    actions = commands.add_parser("scan").add_subparsers(dest="action", required=True)
    for action in ("begin", "done"):
        actions.add_parser(action).add_argument("channel")
    actions.add_parser("show")
    args = parser.parse_args()
    hub = args.hub.resolve()
    state = hub / ".standup"
    if not (hub / ".beads").is_dir() or not (state / "hub.json").is_file():
        parser.error(f"{hub} is not a Standup hub")
    try:
        if args.command == "status":
            data = status(hub, args.include_deferred)
            if args.markdown:
                print(format_status_md(data, show_ids=args.ids))
                return
        elif args.command == "show":
            data = show(hub, args.target)
            if args.markdown:
                print(format_show_md(data, show_ids=args.ids))
                return
        elif args.command == "repo":
            data = repo(hub, args.name)
            if args.markdown:
                sys.stdout.reconfigure(encoding="utf-8")
                print(format_repo_md(data))
                return
        elif args.command == "check":
            data = check(hub)
        else:
            data = scan(state, args.action, getattr(args, "channel", None))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(f"standup {args.command} failed: {exc}")
    print(json.dumps(data, separators=(",", ":")))


if __name__ == "__main__":
    main()
