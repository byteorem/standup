"""Keep what a scan found until the user settles it, and apply what may be applied unasked.

The scan saves findings here before it records how far it read, so closing a session
loses nothing. Only additions are applied without asking, and each can be undone.
"""

import contextlib
import json
import os
import time
from datetime import datetime, timedelta, timezone

import standup

KEEP_SETTLED = timedelta(days=90)
SHOW_SETTLED = 30
SETTLED = ("applied", "kept", "done", "dropped", "undone")


@contextlib.contextmanager
def lock(hub, name, wait=0):
    """Hold a lock the system releases if this process dies."""
    path = hub / ".standup" / f"{name}.lock"
    deadline = time.monotonic() + wait
    with open(path, "a+b") as handle:
        while True:
            try:
                handle.seek(0)
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise ValueError(f"Another session holds the {name} lock. Try again when it finishes.") from None
                time.sleep(0.1)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)


def load(hub):
    path = hub / ".standup" / "findings.json"
    if not path.exists():
        return {"next": 1, "items": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise ValueError(f"{path} is damaged. Move it away and scan again.")
    return data


def save(hub, data):
    oldest = standup.utc(datetime.now(timezone.utc) - KEEP_SETTLED)
    data["items"] = [i for i in data["items"] if i["state"] in ("new", "open") or i["found_at"] >= oldest]
    standup.write_times(hub / ".standup" / "findings.json", data)


def half_read(hub):
    """The threads that were new to a scan that was cut short, until the channel is read to the end."""
    return {ref for refs in load(hub).get("half_read", {}).values() for ref in refs}


def note_half_read(hub, channel, refs):
    """Remember those threads for a channel, or forget them when `refs` is None."""
    with lock(hub, "findings", wait=20):
        data = load(hub)
        noted = data.setdefault("half_read", {})
        if refs is None and channel not in noted:
            return
        if refs is None:
            del noted[channel]
        else:
            noted[channel] = sorted(refs.union(noted.get(channel, [])))
        save(hub, data)


def key(item):
    """What makes a finding the same one when a message is read again. `n` counts items alike in all but text."""
    return (item["ref"], standup.utc(standup.instant(item["at"])), item["kind"], item.get("n", 0))


def number(items):
    """Tell apart several items of one kind from the same message, by their order in it."""
    seen = {}
    for item in items:
        same = (item["ref"], item["at"], item["kind"])
        item["n"] = seen[same] = seen.get(same, -1) + 1
    return items


def tag(item):
    """The mark on a finding's news. Settling again after an undo needs a mark that was not retracted."""
    return item["id"] + (f".{item['undone']}" if item.get("undone") else "")


def bd_run(hub, *args):
    result = standup.run(hub, "bd", *args)
    if result.returncode:
        raise ValueError(f"bd {args[0]} failed: {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout.strip()


def bead(hub, target):
    return standup.bd(hub, "show", target)[0]


def add_news(hub, item, target):
    bd_run(hub, "comments", "add", target,
           f"News at {standup.utc(standup.instant(item['at']))}: {item['summary']} [{tag(item)}]")
    return {"news": target}


def ref_owner(hub, ref):
    return next((r["id"] for r in standup.bd(hub, "list", "--limit", "0") if ref in (r.get("labels") or [])), None)


def create(hub, item, title, labels=(), parent=None):
    # Only one bead carries a reference, so a second task from the same thread goes without.
    labels = [*labels] if ref_owner(hub, item["ref"]) else [item["ref"], *labels]
    args = ["create", title, "--silent", "--description", item["summary"]]
    if labels:
        args += ["-l", ",".join(labels)]
    if parent:
        args += ["--parent", parent, "--no-inherit-labels"]
    if item.get("due"):
        args += ["--due", item["due"]]
    made = bd_run(hub, *args).splitlines()[-1]
    return {"created": made, "as": fingerprint(bead(hub, made))}


def fingerprint(row):
    """What changes when somebody uses a bead."""
    return [row.get("revision"), row.get("comment_count", 0), row.get("dependency_count", 0),
            row.get("dependent_count", 0)]


def automatic(item):
    """What may be done without asking: news on an exact match, and a new ticket that matches nothing."""
    if item["kind"] == "news" and item["match"] == "exact" and item.get("target"):
        return "news"
    if item["kind"] == "assigned" and item["match"] == "none" and item.get("creates") and item["owner"] == "me":
        return "create"
    return None


def record(hub, found):
    """Save new findings, apply the automatic ones, and return them. Known findings are skipped."""
    with lock(hub, "findings", wait=20):
        data = load(hub)
        known = {key(i) for i in data["items"]}
        added = []
        for item in found:
            if key(item) in known:
                continue
            known.add(key(item))
            item = dict(item, id=f"f{data['next']}", state="new", found_at=standup.utc(datetime.now(timezone.utc)))
            data["next"] += 1
            data["items"].append(item)
            added.append(item)
        save(hub, data)
        # An earlier run may have stopped between saving and applying.
        for item in [i for i in data["items"] if i["state"] == "new"]:
            action = automatic(item)
            if action == "news":
                item.update(result=add_news(hub, item, item["target"]), state="applied")
            elif action == "create":
                item.update(result=create(hub, item, item["title"] or item["summary"]), state="applied")
            else:
                item["state"] = "open"
            save(hub, data)
        return added


def pick(data, wanted):
    item = next((i for i in data["items"] if i["id"] == wanted), None)
    if item is None:
        raise ValueError(f"No finding {wanted}")
    return item


def follow(rows, target):
    """The task to use for `target`: itself, or the one that stayed when it was merged into another."""
    kept = {r["id"]: d["depends_on_id"] for r in rows if r["status"] == "closed"
            for d in r.get("dependencies") or [] if d["type"] == "duplicates"}
    passed = set()
    while target in kept and target not in passed:
        passed.add(target)
        target = kept[target]
    return target


def settle(hub, wanted, task=None, new=None, close=None, done=False, drop=False, label=None, parent=None):
    """Carry out the user's answer to one finding."""
    if sum(map(bool, (task, new, close, done, drop))) != 1:
        raise ValueError("Give one of --task, --new, --close, --done or --drop")
    with lock(hub, "findings", wait=20):
        data = load(hub)
        item = pick(data, wanted)
        if item["state"] not in ("open", "undone"):
            raise ValueError(f"{wanted} is already {item['state']}. Undo it first.")
        if task:
            row = bead(hub, task)
            result = add_news(hub, item, task)
            if not ref_owner(hub, item["ref"]):
                # The next message on this thread is then an exact match.
                bd_run(hub, "label", "add", row["id"], item["ref"])
                result["label"] = item["ref"]
            item.update(result=result, state="kept")
        elif new:
            item.update(result=create(hub, item, new, [label] if label else [], parent), state="kept")
        elif close:
            target = item.get("target")
            if not target:
                raise ValueError(f"{wanted} names no task or wait to close")
            target = follow(standup.bd(hub, "list", "--all", "--limit", "0"), target)
            bd_run(hub, "close", target, "--reason", close)
            item.update(result={"closed": target}, state="kept")
        else:
            item["state"] = "done" if done else "dropped"
        save(hub, data)
        return item


def undo(hub, wanted):
    """Reverse what a finding changed, and leave it out of later scans."""
    with lock(hub, "findings", wait=20):
        data = load(hub)
        item = pick(data, wanted)
        result = item.get("result") or {}
        if item["state"] not in SETTLED or item["state"] == "undone":
            raise ValueError(f"{wanted} is {item['state']}, so there is nothing to undo")
        if result.get("created"):
            row = bead(hub, result["created"])
            if fingerprint(row) != result["as"]:
                raise ValueError(f"{row['id']} has changed since the scan made it. Ask before removing it.")
            bd_run(hub, "delete", row["id"], "--force")
        if result.get("news"):
            # Beads keeps every comment, so a second one retracts the first.
            bd_run(hub, "comments", "add", result["news"], f"Retracted: the user undid this [{tag(item)}]")
        if result.get("label"):
            bd_run(hub, "label", "remove", result["news"], result["label"])
        if result.get("closed"):
            bd_run(hub, "reopen", result["closed"])
            if "wait" in (bead(hub, result["closed"]).get("labels") or []):
                bd_run(hub, "update", result["closed"], "--status", "blocked")
        # What the user settled goes back to them. What the scan did by itself stays undone unless they ask.
        item["state"] = "undone" if item["state"] == "applied" else "open"
        item["undone"] = item.get("undone", 0) + 1
        item.pop("result", None)
        save(hub, data)
        return item


def settled(hub):
    """What was filed unasked or answered lately, newest first. It gives the ID that an undo needs."""
    items = [i for i in load(hub)["items"] if i["state"] in SETTLED and i["state"] != "undone"]
    titles = {r["id"]: r["title"] for r in standup.bd(hub, "list", "--all", "--limit", "0")} if items else {}
    shown = []
    for item in items[:-SHOW_SETTLED - 1:-1]:
        result = item.get("result") or {}
        task = result.get("created") or result.get("news") or result.get("closed") or item.get("target")
        shown.append({**{k: item.get(k) for k in ("id", "state", "kind", "ref", "who", "summary", "found_at")},
                      "task": task, "title": titles.get(task) or item.get("title")})
    return shown


def waiting(hub):
    """What the user has still to settle, with the title of each task it names."""
    items = [i for i in load(hub)["items"] if i["state"] == "open"]
    if items:
        rows = standup.bd(hub, "list", "--all", "--limit", "0")
        titles = {r["id"]: r["title"] for r in rows}
        for item in items:
            item["target"] = follow(rows, item.get("target"))
            # Of two tasks that were merged, only the one that stayed is a choice.
            others = dict.fromkeys(follow(rows, c) for c in item.get("candidates", []))
            item["candidates"] = [c for c in others if c != item["target"]]
            named = [item["target"], *item["candidates"]]
            item["titles"] = {k: titles[k] for k in named if k in titles}
    return items
