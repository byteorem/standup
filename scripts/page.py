"""Write the overview page: one local HTML file with everything open, for reading in a browser."""

import html
from datetime import datetime
from pathlib import Path

import standup

STYLE = """
:root{color-scheme:light dark;--bg:#fafaf9;--card:#fff;--fg:#1c1917;--dim:#6b6560;--line:#e4e0db;--accent:#1d6fd1;--hot:#b4380e;--ok:#2f7d4f}
@media(prefers-color-scheme:dark){:root{--bg:#161514;--card:#1f1e1c;--fg:#eceae6;--dim:#a19b94;--line:#35322f;--accent:#7ab4f5;--hot:#f0926b;--ok:#7cc79a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,"Segoe UI",sans-serif}
main{max-width:1120px;margin:0 auto;padding:32px 24px 64px}
header{display:flex;flex-wrap:wrap;gap:8px 24px;align-items:baseline;justify-content:space-between;margin-bottom:24px}
h1{font-size:26px;margin:0}h2{font-size:17px;margin:0 0 8px;display:flex;justify-content:space-between}
h2 span,.dim,time{color:var(--dim);font-weight:400;font-size:14px}
.tail{margin:0 0 24px;padding:10px 14px;border:1px solid var(--line);border-radius:8px;background:var(--card)}
.groups{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));gap:28px;align-items:start}
.wide{grid-column:1/-1}
.wide .groups{gap:12px 28px}
.hot h2{color:var(--hot)}
details{background:var(--card);border:1px solid var(--line);border-radius:8px;margin-bottom:8px}
summary{cursor:pointer;padding:10px 14px;list-style:none}summary::-webkit-details-marker{display:none}
summary b{font-weight:600;display:block}summary .dim{display:block}
summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:8px}
.body{padding:4px 14px 14px;border-top:1px solid var(--line);font-size:15px;overflow-wrap:anywhere}
.body h3{font-size:14px;margin:14px 0 4px;color:var(--dim);font-weight:600}.body p{margin:8px 0;white-space:pre-line}
.next{color:var(--accent);font-weight:600}
ul{list-style:none;margin:0;padding:0}ul ul{padding-left:22px}li{padding:2px 0 2px 24px;position:relative}
li>i{position:absolute;left:0;font-style:normal;color:var(--dim)}li.done>i{color:var(--ok)}li.wait>i{color:var(--hot)}li.done>span{color:var(--dim)}
.hist li{padding-left:0}
"""
# Reload when the tab is looked at again, and keep open what was open.
SCRIPT = """
const all=()=>[...document.querySelectorAll('details')];
const keep=()=>history.replaceState(null,'','#'+(all().filter(d=>d.open).map(d=>d.id).join(',')||'none'));
const kept=location.hash.slice(1);if(kept)all().forEach(d=>{d.open=kept.split(',').includes(d.id)});
all().forEach(d=>d.addEventListener('toggle',keep));
let away=false;document.addEventListener('visibilitychange',()=>{if(document.hidden)away=true;else if(away)location.reload()});
"""


def esc(value):
    return html.escape(str(value))


def tree(nodes):
    if not nodes:
        return ""
    lines = []
    for node in nodes:
        waits = standup._open(node.get("waits", []))
        after = standup._open(node.get("blocked_by", []))
        done = node["status"] == "closed"
        kind, mark = ("done", "✓") if done else ("wait", "…") if waits else ("", "●" if node["status"] == "in_progress" else "○")
        notes = [f"waiting on {standup._fmt_wait_inline(w)}" for w in waits]
        if after:
            notes.append("after " + ", ".join(b["title"] for b in after))
        if node.get("due_at") and not done:
            notes.append(f"due {standup._fmt_date(node['due_at'])}")
        note = f'<br><span class="dim">{esc("; ".join(notes))}</span>' if notes and not done else ""
        lines.append(f'<li class="{kind}"><i aria-hidden="true">{mark}</i><span>{esc(node["title"])}</span>{note}'
                     f'{tree(node.get("subtasks", []))}</li>')
    return f"<ul>{''.join(lines)}</ul>"


def body(data):
    task, parts = data["task"], []
    step = standup.next_step(data)
    if step:
        parts.append(f'<p><span class="next">Next:</span> {esc(step)}</p>')
    log = task.get("comments", [])
    state = standup.last(log, "state")
    if state:
        parts.append(f"<h3>Where it stands, {esc(standup._fmt_date(state['created_at']))}</h3><p>{esc(state['text'])}</p>")
    parts += [f"<p>{esc(task[f])}</p>" for f in ("description", "notes") if task.get(f)]
    if task.get("subtasks"):
        parts.append(f"<h3>Steps</h3>{tree(task['subtasks'])}")
    waits = [w for w in standup._open(task.get("waits", []))]
    if waits:
        rows = "".join(f"<li>{esc(standup._fmt_wait_inline(w))}"
                       + "".join(f'<br><span class="dim">{esc(standup._fmt_entry(e))}</span>' for e in w.get("comments", [])[-3:])
                       + "</li>" for w in waits)
        parts.append(f'<h3>Waiting on</h3><ul class="hist">{rows}</ul>')
    if task.get("refs"):
        parts.append(f"<h3>References</h3><p>{esc(', '.join(task['refs']))}</p>")
    history = [e for e in log if e is not state][-standup.HISTORY_SHOWN:]
    if history:
        parts.append('<h3>History</h3><ul class="hist">' + "".join(f"<li>{esc(standup._fmt_entry(e))}</li>" for e in history) + "</ul>")
    return "".join(parts) or '<p class="dim">Nothing more recorded.</p>'


def progress(data):
    counts, task = data["counts"], data["task"]
    total = counts["open_subtasks"] + counts["deferred_subtasks"] + counts["closed_subtasks"]
    due = f" · due {standup._fmt_date(task['due_at'])}" if task.get("due_at") else ""
    step = standup.next_step(data)
    return f"{counts['closed_subtasks']} of {total} done{due}" + (f" · next: {step}" if step else "")


def card(group, item, why, data):
    line = f'<span class="dim">{esc(" · ".join(why))}</span>' if why else ""
    return (f'<details id="{esc(group)}-{esc(item["id"])}"><summary><b>{esc(item["title"])}</b>{line}</summary>'
            f'<div class="body">{body(data)}</div></details>')


def write(hub):
    data = standup.status(hub, include_deferred=False)
    groups = standup.overview(data)
    agents = {i["id"]: i["agent"] for items in data.values() if isinstance(items, list)
              for i in items if isinstance(i, dict) and i.get("agent")}
    snapshot = (standup.issues(hub, "list", "--all"), standup.issues(hub, "blocked"), agents)

    def look(key):
        return standup.show(hub, key, snapshot)

    # Whole trees of open work. Steps that only wait their turn are shown there and not on their own.
    rows = snapshot[0]
    projects = [i for g in ("parents", "stuck", "actionable", "replies") for i in data.get(g, [])
                if i.get("subtasks") and i.get("parent") not in rows]
    held = {i["id"] for i in projects}

    def root(key):
        while rows[key].get("parent") in rows:
            key = rows[key]["parent"]
        return key

    groups["later"] = [i for i in groups["later"] if root(i["id"]) not in held]
    sections = []
    for key, heading in standup.HEADINGS:
        if groups[key]:
            cards = "".join(card(key, i, i["why"], look(i["id"])) for i in groups[key])
            sections.append(f'<section class="{"hot" if key == "needs_you" else ""}"><h2>{heading}'
                            f"<span>{len(groups[key])}</span></h2>{cards}</section>")
    if projects:
        trees = "".join(
            f'<details open id="project-{esc(i["id"])}"><summary><b>{esc(i["title"])}</b><span class="dim">'
            f'{esc(progress(view))}</span></summary><div class="body">{tree(view["task"]["subtasks"])}</div></details>'
            for i in sorted(projects, key=lambda i: (i.get("priority", 2), i.get("due_at") or "9999"))
            for view in [look(i["id"])])
        sections.append(f'<section class="wide"><h2>Projects<span>{len(projects)}</span></h2>'
                        f'<div class="groups">{trees}</div></section>')
    if data["backlog"]:
        cards = "".join(card("backlog", i, [i["repo"]] if i.get("repo") else [], look(i["id"])) for i in data["backlog"])
        sections.append(f"<section><h2>Backlog<span>{len(data['backlog'])}</span></h2>{cards}</section>")
    tail = []
    if data["review_count"]:
        tail.append(f"{standup._count(data['review_count'], 'thing')} from the last scan to look at.")
    if groups["stale"]:
        tail.append("No movement for a while: " + ", ".join(f"{i['title']} ({i['quiet_days']} days)" for i in groups["stale"]) + ".")
    now = datetime.now()
    path = hub / ".standup" / "overview.html"
    path.write_text(
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Standup</title>'
        f'<meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}</style></head><body><main>'
        f"<header><h1>Standup</h1><time>Updated {now:%A} {now.day} {now:%B}, {now:%H:%M}</time></header>"
        + (f'<p class="tail">{esc(" ".join(tail))}</p>' if tail else "")
        + (f'<div class="groups">{"".join(sections)}</div>' if sections else "<p>Nothing open.</p>")
        + f"</main><script>{SCRIPT}</script></body></html>\n", encoding="utf-8", newline="\n")
    return Path(path)
