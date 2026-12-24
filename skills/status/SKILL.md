---
name: status
description: Use in a Standup hub to show where work stands (what's on my plate, what needs me, what are my agents doing, the backlog), or to come back to one task (where did I leave off, let's look at the migration). Stays local to the hub. Use scan for news from email and tickets.
argument-hint: "[task]"
---

# Status

This only reads. Do not search channels.

## Overview

```bash
uv run --script "${CLAUDE_PLUGIN_ROOT}/scripts/standup.py" status --markdown
```

Show the output as it is, unless the user or `CLAUDE.md` asks for another view. Then add one or two sentences on what looks most pressing and why, from priority, dates, and who is waiting. Add `--ids` when you need the IDs to act, `--include-deferred` for hidden tasks, and `--backlog` for the backlog.

- **Things from the last scan to look at:** offer to go through them, and follow the review steps of the `scan` skill.
- **Items with no movement:** offer to go through them. Take one at a time, the way a project manager would: say what it is and how long it has been quiet, and ask whether to keep it, chase someone, hide it until a date, or close it. `overview.stale` in the output without `--markdown` lists them. Skip the ones whose silence makes sense.
- **An agent waiting for an answer:** the user answers in its own session, from agent view or with `claude attach`.

## One task

People rarely give the exact title. Work out which task they mean from the conversation or the overview, and ask only when it is unclear.

```bash
uv run --script "${CLAUDE_PLUGIN_ROOT}/scripts/standup.py" show "<ID or title>" --markdown
```

Lead with one or two sentences on where it stands and what is next. Then show what the output adds to that, such as the steps, the waits and the history. Leave out what you just said, and the heading when it only names the task they asked about. "Earlier text" in the history is the longer version from before the task was shortened. Read it with `show "<ID>" --earlier` when they ask for a detail that isn't in the rest.
