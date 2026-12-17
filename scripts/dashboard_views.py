"""Render the dashboard and the underlying Beads inventory from one snapshot."""

import html
import json
import re

import standup


def plain(value):
    # A comment may itself contain Obsidian embeds, links or callout syntax.
    text = html.escape(str(value), quote=False)
    return re.sub(r"[\\\[\]`*_#|~!{}^$]", lambda m: f"&#{ord(m[0])};", text).replace("\n", "<br>")


def day(value):
    return standup.instant(value).astimezone().date().isoformat() if value else ""


def fold(label, body, icon=""):
    return f"\n\n> [!abstract{icon}]- {label}\n> " + body.replace("\n", "\n> ")


def priority(row):
    return {0: "Urgent", 1: "High", 2: "Normal", 3: "Low", 4: "Backlog"}.get(
        row.get("priority"), "Unset"
    )


class Views:
    def __init__(self, rows, ready, blocked, now):
        self.rows = rows
        self.context = {}
        self.ready = ready
        self.blocked = blocked
        self.now = now
        self.blocks, self.dependents, self.children = standup.relationships(rows, {})
        self.waits = {k for k, r in rows.items() if "wait" in r.get("labels", [])}
        self.roots = [k for k, r in rows.items() if r.get("parent") not in rows]
        self.owner = {}
        for root in self.roots:
            for key in self.walk(root):
                self.owner[key] = root
        if len(self.owner) != len(rows):
            raise ValueError("Cycle in Beads parent relationships")
        self.cards = [
            k
            for k in self.roots
            if k not in self.waits and self.live(k) and not standup.direct_deferral(rows[k], now)[1]
        ]

    def live(self, key):
        return self.rows[key]["status"] != "closed"

    def walk(self, key):
        yield key
        for child in self.children[key]:
            yield from self.walk(child)

    def sources(self, key):
        keys = set(self.walk(key))
        keys.update(b for k in list(keys) for b in self.blocks[k])
        return {k: self.rows[k] for k in sorted(keys)}

    def link(self, key):
        return f"[[Records/{key}|{plain(self.rows[key]['title'])}]]"

    def links(self, keys):
        return "\n".join("- " + self.link(k) for k in keys)

    def branch(self, key, expanded=False):
        children = self.children[key]
        waits = [k for k in self.blocks[key] if k in self.waits]
        line = f"{self.link(key)} <small>{key}</small>"
        if not children and not waits:
            icon = "done" if not self.live(key) else "wait" if key in self.waits else "open"
            return f'<span class="{icon}"></span>' + line
        lines = [f"[!branch]{'+' if expanded else '-'} {line}"]
        lines.extend(self.branch(k) for k in children)
        lines.extend(f'<span class="wait"></span>{self.link(k)} <small>{k}</small>' for k in waits)
        return "> " + "\n\n".join(lines).replace("\n", "\n> ")

    def tree(self):
        parts = [
            "---\ncssclasses: [bead-tree]\n---\n# Beads",
            f"Total · {len(self.rows)}　 /　 [[Overview|Last refresh]]",
        ]
        for heading, keys in [
            ("Tasks", [k for k in self.roots if k not in self.waits and self.live(k)]),
            ("Waits", sorted(self.waits)),
            ("Closed tasks", [k for k in self.roots if k not in self.waits and not self.live(k)]),
        ]:
            if keys:
                parts.append("## " + heading)
                parts.extend(self.branch(k, heading == "Tasks" and i == 0) for i, k in enumerate(keys))
        return "\n\n".join(parts)

    def comments(self, key):
        return [
            f"{day(c.get('created_at'))} · {plain(c.get('text', ''))}"
            for c in self.rows[key].get("comments", [])
        ]

    def record(self, key):
        r = self.rows[key]
        parts = [
            "---\ncssclasses: [raw-bead]\n---",
            f"<small>BEADS　 /　 {key}</small>",
            "# " + plain(r["title"]),
            f"{plain(r['status'])} · {priority(r)} priority",
        ]
        root = self.owner[key]
        if root in self.cards:
            parts.append(f"[[Tasks/{root}|Open in My work]]")
        if r.get("parent") in self.rows:
            parts.append("Parent · " + self.link(r["parent"]))
        for field in ["description", "notes", "due_at", "defer_until", "labels", "close_reason"]:
            if r.get(field):
                parts.extend(["## " + field.replace("_", " ").capitalize(), plain(r[field])])
        for heading, keys in [
            ("Subtasks", self.children[key]),
            ("Depends on", self.blocks[key]),
            ("Blocks", self.dependents[key]),
        ]:
            if keys:
                parts.extend(["## " + heading, self.links(keys)])
        if self.comments(key):
            parts.extend(["## Comments", "\n\n".join(self.comments(key))])
        raw = json.dumps(r, ensure_ascii=False, indent=2)
        return "\n\n".join(parts) + fold("Raw record · JSON", "```json\n" + raw + "\n```")

    def status(self, key):
        if (
            key in self.blocked
            or self.rows[key]["status"] == "blocked"
            or any(self.live(b) for b in self.blocks[key])
        ):
            return (
                "Waiting"
                if any(b in self.waits and self.live(b) for b in self.blocks[key])
                else "Blocked"
            )
        if self.rows[key]["status"] == "in_progress":
            return "In progress"
        return "Ready" if key in self.ready and not any(map(self.live, self.children[key])) else "Open"

    def ticket(self, key, summary):
        r = self.rows[key]
        status = self.status(key)
        due = day(r.get("due_at"))
        sources = self.sources(key)
        refs = sorted(
            {label for item in sources.values() for label in item.get("labels", []) if ":" in label}
        )
        project = refs[0].split(":")[0] if refs else key
        props = {
            "title": r["title"],
            "priority": priority(r),
            "due": due or "—",
            "project": project,
            "status": status,
        }
        header = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in props.items())
        parts = [
            f"---\ncssclasses: [standup-ticket]\n{header}\n---",
            "# " + plain(r["title"]),
            f'<span class="tagline">{status} · {priority(r)} priority'
            + (f" · Due {due}" if due else "")
            + "</span>",
        ]
        if summary:
            parts.extend(
                [
                    "## Summary",
                    plain(summary["summary"]),
                    f"<small>AI summary · {day(summary['at'])}</small>",
                ]
            )
        else:
            parts.extend(
                [
                    "## Description",
                    plain(r.get("description") or r.get("notes") or "No description recorded."),
                ]
            )
        blockers = {b for k in self.walk(key) if self.live(k) for b in self.blocks[k] if self.live(b)}
        for b in sorted(blockers):
            when = day(self.rows[b].get("due_at"))
            detail = self.link(b)
            if when:
                detail += (" · Expected " if b in self.waits else " · Due ") + when
                if when < self.now.astimezone().date().isoformat():
                    detail += " · Overdue"
            parts.append(
                "> [!warning] " + ("Waiting on" if b in self.waits else "Blocked by") + "\n> " + detail
            )
        kids = self.children[key]
        if kids:
            n = sum(not self.live(k) for k in kids)
            parts.extend(
                [
                    f"## Subtasks　<small>{n} of {len(kids)} done</small>",
                    f'<progress value="{n}" max="{len(kids)}"></progress>',
                ]
            )
            items = []
            for k in kids:
                cls, label = ("", "Open") if self.live(k) else (" done", "Closed")
                items.append(
                    f'<span class="standup-check{cls}" role="img" aria-label="{label}"></span>'
                    + self.link(k)
                )
            parts.append("  \n".join(items))
        parts.append(f"[[Records/{key}|View underlying bead]]")
        text = "\n\n".join(parts)
        if summary and r.get("description"):
            text += fold("Original description", plain(r["description"]))
        if refs:
            related = []
            for ref in refs:
                item = self.context.get(ref)
                suffix = ""
                if item:
                    suffix = f" · {plain(item['title'])} · {plain(item['status'])}"
                elif ref in self.context:
                    suffix = " · Unavailable"
                related.append(plain(ref) + suffix)
            text += fold("Related work", "  \n".join(related), "|related")
        activity = sorted((line + " · " + k for k in sources for line in self.comments(k)), reverse=True)
        if activity:
            text += fold("Activity", "  \n".join(activity), "|activity")
        return text

    def pages(self, summaries):
        pages = {"Beads.md": self.tree()}
        pages.update({f"Records/{k}.md": self.record(k) for k in self.rows})
        pages.update({f"Tasks/{k}.md": self.ticket(k, summaries.get(k)) for k in self.cards})
        return pages
