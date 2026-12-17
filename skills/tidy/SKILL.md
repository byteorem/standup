---
name: tidy
description: Use in a Standup hub when the user asks to audit, review, clean up, or tidy the hub's open tasks and waits.
---

# Tidy

Audit the hub's open tasks and waits without changing anything until approved.

```bash
uv run --script "${CLAUDE_PLUGIN_ROOT}/scripts/standup.py" check
```

Inspect all open tasks and waits (`bd list --limit 0`), including deferred work. Read descriptions, notes and relevant comments before proposing changes. Review related items together—parents, subtasks, dependencies and shared waits—in small readable chunks when the hub is large.

Propose one numbered list of suggestions (per chunk if needed):

- **Structural findings**: address unblocked, deferred or orphaned waits, wait-on-wait dependencies, unreferenced replies and duplicate references. Ignore custom `key:value` labels defined by conventions, and ask the user which bead should own a genuine duplicate reference. Report remote warnings without removing remotes.
- **Embedded waits**: split a task that is really waiting on something outside the user's control into a task and a standalone wait.
- **Ownership and scope**: each task or subtask holds its own outcome and scope-specific context; blocker details and follow-ups live on the wait; raw source material stays in its channel and implementation plans stay in the repo. Keep brief summaries that let a task make sense on its own, and remove context only when a link actually reaches it.
- **Traceability**: flag plain-text mentions of outside threads, tickets, repos or blockers that lack a reference or wait, and standalone tasks whose outcome or reason is unclear. Do not add blocking dependencies just to link related tasks, and allow waits with no outside reference when none exists.

Keep the review local to the hub by default. Do not search channels, run a scan, modify sibling repo tasks or change closed tasks. Preserve IDs and existing wait news or follow-up comments (`News at ...`). If resolving a gap requires reading a channel or repo, say so instead of looking it up unasked.

For each suggestion, state what would change, where retained context lives and any ambiguity. Apply nothing until the user replies. After applying approved changes, rerun `standup.py check` and report any remaining findings and what was reviewed.
