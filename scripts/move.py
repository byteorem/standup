"""Fold the open beads of connected repos into the hub, so each piece of work has one bead.

Every bead that moves records where it came from. A move that stopped partway continues
from there, and running it again copies nothing twice.
"""

import json
from datetime import datetime

import standup


def origin_of(row):
    """The repo beads a hub bead holds in full. The comment that says so is written last."""
    marks = set()
    for comment in row.get("comments") or []:
        first = (comment.get("text") or "").split("\n", 1)[0]
        if first.startswith("Moved from "):
            marks.add(first[len("Moved from "):].split(": ", 1)[0])
    return marks


def stores(hub):
    """Each connected repo with a store of its own, and what kept the others out."""
    found, problems = [], []
    repos, warnings = standup.registered_repos(hub)
    for name, location, _ in repos:
        try:
            read = standup.repo_store((hub / location).resolve(), hub)
            if read:
                found.append((name, (hub / location).resolve(), read))
        except (OSError, ValueError) as exc:
            problems.append(f"{name}: {standup.brief(exc)}")
    return found, problems + warnings


def survey(hub, skip=(), backlog=(), tasks=()):
    rows = standup.issues(hub, "list", "--all")
    _, dependents, _ = standup.relationships(rows, {})
    moved = {mark: key for key, row in rows.items() for mark in origin_of(row)}
    # Created by a move that stopped before it was complete.
    begun = {(row.get("metadata") or {}).get("moving_from"): key for key, row in rows.items()}
    owners = {}
    for key, row in rows.items():
        if row["status"] != "closed":
            for label in standup.strings(row, "labels"):
                owners.setdefault(label, key)
    result, (found, problems) = [], stores(hub)
    for name, path, read in found:
        try:
            beads = {r["id"]: r for r in read("list", "--all", "--include-comments", "--limit", "0")}
        except (OSError, ValueError) as exc:
            problems.append(f"{name}: {standup.brief(exc)}")
            continue
        live = {k: r for k, r in beads.items() if r["status"] != "closed" and k not in skip and f"{name}:{k}" not in skip}
        steps = []
        for key in sorted(live, key=lambda k: depth(beads, k)):
            row, ref = live[key], f"{name}:{key}"
            step = {"ref": ref, "id": key, "title": row["title"], "status": row["status"]}
            owner = owners.get(ref)
            holders = []
            if owner and "wait" in standup.strings(rows[owner], "labels"):
                step["wait"] = owner
                holders = [d for d in dependents[owner] if rows[d]["status"] != "closed"]
            if ref in begun:
                step["begun"] = begun[ref]
            if ref in moved:
                step.update(action="finish", into=moved[ref])
            elif key in backlog or ref in backlog:
                step["action"] = "backlog"
            elif len(holders) == 1:
                step.update(action="join", into=holders[0])
            elif owner and "wait" not in step:
                step.update(action="join", into=owner)
            elif row.get("parent") in live:
                step.update(action="step", under=f"{name}:{row['parent']}")
            elif key not in tasks and ref not in tasks and (
                    row.get("priority") == 4 or row["status"] == "deferred") and not row.get("defer_until"):
                step["action"] = "backlog"
            else:
                step["action"] = "new"
            if step.get("into"):
                step["into_title"] = rows[step["into"]]["title"]
            if holders and step.get("into") not in holders:
                step["holds_up"] = holders
            steps.append(step)
        result.append({"repo": name, "path": path, "read": read, "beads": beads, "steps": steps})
    return result, moved, set(owners), problems


def depth(beads, key):
    seen = []
    while key in beads and key not in seen:
        seen.append(key)
        key = beads[key].get("parent")
    return len(seen), seen[0]


def plan(hub, **choices):
    result, _, _, problems = survey(hub, **choices)
    return {"repos": [{"repo": r["repo"], "move": r["steps"]} for r in result if r["steps"]], "problems": problems}


def about(row):
    """Everything a bead says about its work. The hub keeps it in one field."""
    parts = [row.get("description")]
    parts += [f"{name}:\n{row[field]}" for name, field in
              (("Notes", "notes"), ("Design", "design"), ("Done when", "acceptance_criteria")) if row.get(field)]
    return "\n\n".join(p for p in parts if p)


def history(ref, row, whole):
    parts = [f"Moved from {ref}: {row['title']}"] + ([about(row)] if whole else [])
    parts += [f"{c['created_at'][:10]}: {c['text']}" for c in
              sorted(row.get("comments") or [], key=lambda c: c["created_at"])]
    return "\n\n".join(p for p in parts if p)


def local_day(value):
    return standup.instant(value).astimezone().date().isoformat()


def apply(hub, **choices):
    result, places, owned, problems = survey(hub, **choices)
    if not any(r["steps"] for r in result):
        return {"moved": [], "problems": problems}
    kept = hub / ".standup" / "backups" / datetime.now().strftime("%Y%m%d-%H%M%S")
    kept.mkdir(parents=True)

    def export(folder, name, env=None):
        done = standup.run(folder, "bd", "export", "-o", str(kept / f"{name}.jsonl"), env=env)
        if done.returncode or not (kept / f"{name}.jsonl").exists():
            raise ValueError(f"Could not back up {name}, so nothing was moved: {done.stderr.strip()}")

    export(hub, "hub")
    for repo in result:
        export(repo["path"], f"repo-{repo['repo']}", repo["read"].env)

    def bd(*args):
        done = standup.run(hub, "bd", *args)
        if done.returncode:
            raise ValueError(f"bd {args[0]} failed: {done.stderr.strip() or done.stdout.strip()}")
        return done.stdout.strip()

    def write(text, *args):
        # A long text does not fit on a Windows command line.
        page = kept / "text.md"
        page.write_text(text, encoding="utf-8", newline="\n")
        return bd(*args, str(page))

    def order(later, earlier):
        try:
            bd("dep", "add", later, earlier)
        except ValueError as exc:
            if "already" not in str(exc) and "exists" not in str(exc):
                problems.append(f"{later} should come after {earlier}: {standup.brief(exc)}")

    moved = []
    for repo in result:
        for step in repo["steps"]:
            ref, row = step["ref"], repo["beads"][step["id"]]
            joins = step["action"] == "join"
            if step["action"] == "finish":
                target = step["into"]
            else:
                if joins:
                    target = step["into"]
                elif step.get("begun"):
                    target = step["begun"]
                else:
                    args = ["create", row["title"], "--silent", "--priority", str(row.get("priority", 2)),
                            "--metadata", json.dumps({"repo": repo["repo"], "moving_from": ref})]
                    if row.get("due_at"):
                        args += ["--due", local_day(row["due_at"])]
                    if row.get("defer_until") and step["action"] != "backlog":
                        args += ["--defer", local_day(row["defer_until"])]
                    if step["action"] == "step" and step["under"] in places:
                        args += ["--parent", places[step["under"]], "--no-inherit-labels"]
                    text = about(row)
                    made = write(text, *args, "--body-file") if text else bd(*args)
                    target = made.splitlines()[-1]
                # These can be repeated, so a move that stopped here goes through them again.
                labels = [x for x in row.get("labels") or [] if x not in owned and x not in ("wait", "backlog")]
                if step["action"] == "backlog":
                    labels.append("backlog")
                for label in labels:
                    bd("label", "add", target, label)
                owned.update(x for x in labels if ":" in x)
                status = "deferred" if step["action"] == "backlog" else row["status"]
                if status == "in_progress" or status == "deferred" and not joins and not row.get("defer_until"):
                    bd("update", target, "--status", status)
                write(history(ref, row, whole=joins), "comments", "add", target, "-f")
            places[ref] = target
            if ref not in origin_of(next(r for r in standup.bd(hub, "list", "--id", target, "--all",
                                                               "--include-comments", "--limit", "0"))):
                raise ValueError(f"{ref} did not arrive in {target}. Its repo bead is still open.")
            if step.get("wait"):
                for holder in step.get("holds_up", []):
                    if holder != target:
                        order(holder, target)
                bd("close", step["wait"], "--reason", f"The work is now tracked here as {target}")
            moved.append({"ref": ref, "title": step["title"], "action": step["action"], "now": target})
    (kept / "text.md").unlink(missing_ok=True)
    # Order between steps, once every step has its place.
    for repo in result:
        for step in repo["steps"]:
            for dep in repo["beads"][step["id"]].get("dependencies") or []:
                before, after = places.get(f"{repo['repo']}:{dep['depends_on_id']}"), places[step["ref"]]
                if dep.get("type") != "blocks" or not before or before == after:
                    continue
                order(after, before)
    # Closing comes last, and children first, because bd refuses to close a parent with open children.
    for repo in result:
        for step in reversed(repo["steps"]):
            done = standup.run(repo["path"], "bd", "close", step["id"], "--force", "--reason",
                               f"Moved to the Standup hub as {places[step['ref']]}", env=repo["read"].env)
            if done.returncode:
                problems.append(f"{step['ref']} was copied but not closed: {standup.brief(done.stderr)}")
    return {"moved": moved, "backup": str(kept), "problems": problems}
