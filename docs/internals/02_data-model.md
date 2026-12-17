# Data model

[Beads](https://github.com/gastownhall/beads) owns all task and wait writes. The [guide](../../skills/setup/assets/STANDUP.md) gives the commands.

| Term | Representation |
| --- | --- |
| Task | Hub bead with Beads priority and optional due date |
| Subtask | Task with a parent, created without label inheritance |
| Wait | Bead labelled `wait`, normally blocked, that one or more tasks depend on |
| Expected date | Wait's due date |
| Owed reply | Task labelled `reply` with a thread reference |
| Defer | Task's `defer_until` |
| Reference | Label `<channel>:<ID>` or `<repo name>:<task ID>` |
| Repo task | Work in the repo's own system |
| Suggestion, status update | Conversation only in the hub |

## Why separate waits

A task can wait on several things and several tasks can share one wait. A separate bead gives each wait its own comments, age and outcome. Its label distinguishes it from an ordinary dependency between tasks even if its status changes. A closed task still contributes to Beads' dependent count. Only live edges establish whether a wait is orphaned.

A reference goes on the bead that owns the ID so a scan checks it once. Channel names and repo names share a namespace. The three built-in label forms above all support lookups. Extra labels need conventions to carry meaning across sessions.

## Ownership and traceability

Each fact has one authoritative home, and edges replace copies:

- **Channel** owns raw threads, messages and tickets.
- **Repo** owns implementation plans and execution. A hub handoff puts the outcome, context and hub task ID on the repo task it creates, and the repo owns it from there.
- **Task or subtask** owns its own outcome and the context specific to that scope. Subtasks rely on parentage for broader background rather than repeating it, and parents do not repeat subtask specifics.
- **Wait** owns blocker context, its reference, expected date and news or follow-up comments.

Where understanding a task depends on information kept elsewhere, preserve an explicit path to it through a parent, dependency or reference. Three qualifications keep this practical:

- **Keep useful summaries.** A task should still make sense when read alone; a short note on why a blocker matters is fine even when the wait holds the full history. Verify that the remaining link actually reaches omitted details before removing them.
- **Do not invent blocking dependencies for navigation.** A dependency changes what is actionable. Two related tasks may have no ordering relationship, so keep necessary context rather than adding a fake blocker.
- **Allow context without an outside source.** Verbal asks, personal decisions and missing sent mail are legitimate; unreferenced waits exist for that case.

## Hub hygiene

Structural invariants can be checked mechanically without model judgment, while duplication, embedded waits and unlinked prose require review. [standup.py](../../scripts/standup.py) exposes a read-only `check` command over the full open store (including deferred work) so [the tidy skill](../../skills/tidy/SKILL.md) starts from exact structural findings before reviewing meaning. Wait comments hold scan timestamps (`News at ...`), so cleanup preserves them rather than rewriting history. Routine `status` output stays focused on daily work instead of repeating full hygiene checks.

## Where things stand

[The script](../../scripts/standup.py) joins the full open list before filtering deferred work. A deferred task can still keep a wait alive. Beads can return an expired deferral as ready while its status still says deferred. In-progress work comes from the list. The blocked view catches subtasks blocked through a parent. Beads 1.4.0 lists all blocked tasks without a limit flag.

A parent can be ready while its subtasks remain open. It gives context in that case. Parentage is separate from order of work, and disabling label inheritance keeps a parent's references off its subtasks. An owed reply still identifies somebody waiting on the user even when the reply itself is stuck.

Wait deadlines use the local calendar day so a morning deadline doesn't trigger a nudge that afternoon. Comments can leave the bead's update time unchanged, so the latest activity takes both into account.

For single-task drill-downs ([the status skill](../../skills/status/SKILL.md)), `standup.py show` reads the full store (`bd list --all --limit 0`) so a task's tree includes closed subtasks and resolved waits alongside open work. Direct waits and task dependencies stay on the node that owns them—with inherited parent blockers reported once at the root—so a tree does not repeat a parent's wait on every subtask. Comments are fetched only for beads in the inspected tree and its waits. Both `status` and `show` accept `--markdown` (and `--ids`) so Python handles deterministic grouping and formatting instead of the model re-rendering raw JSON.

## Temporary work

A sent status update already has a home at its destination. Copying it onto the task would bury working notes and could go stale. An unapproved suggestion leaves no task to clean up.
