---
name: status
description: Use in a Standup hub to show where work stands (what's on my plate, list tasks, overview) or to drill down into one task's full tree, waits, dependencies and history. Stays local to the hub; use scan for outside channel updates and tidy for hub cleanup.
argument-hint: "[task]"
---

# Status

Read-only view of the hub. Change no tasks and do not search outside channels or repos unless the user asks.

## Overview (no task named)

```bash
uv run --script "${CLAUDE_PLUGIN_ROOT}/scripts/standup.py" status --markdown
```

Add `--include-deferred` when the user asks for deferred tasks, or `--ids` when they ask for task IDs. Show the rendered output directly, adapting only if the user or `CLAUDE.md` Conventions ask for a different view.

## Task drill-down (a task or wait is named or implied)

The user will rarely give an exact title or ID—they may refer to a task loosely or from context (e.g. "the DC move", "that DBA thing", "the second one"). Use conversation context—or check `standup.py status` / `bd list --all --limit 0` if you haven't seen the tasks yet—to judge which task they mean. Ask only if it's genuinely ambiguous.

Once you know the target, fetch its tree and details:

```bash
uv run --script "${CLAUDE_PLUGIN_ROOT}/scripts/standup.py" show "<id or exact title>" --markdown
```

Add `--ids` if the user asks for IDs. Lead with a brief 1–2 sentence summary of where the task stands and what's next, then show the rendered tree and details.
