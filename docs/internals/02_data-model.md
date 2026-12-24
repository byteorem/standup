# Data model

[Beads](https://github.com/gastownhall/beads) holds every task, in one store in the hub. The [guide](../../skills/setup/assets/STANDUP.md) gives the commands.

| Term | Representation |
| --- | --- |
| Task | Bead with Beads priority and optional due date |
| Subtask | Task with a parent, created without label inheritance |
| Wait | Bead labelled `wait`, normally blocked, that one or more tasks depend on |
| Expected date | Wait's due date |
| Owed reply | Task labelled `reply` with a thread reference |
| Watched task | Task labelled `watch`. Its due date is when to look again |
| Backlog item | Bead labelled `backlog`, with status `deferred` and no date |
| Defer | Task's `defer_until` |
| Reference | Label `<channel>:<ID>` |
| Repo of a task | `repo` in the bead's metadata |
| Entry | Comment |
| Finding | Item in `.standup/findings.json` |

## Why Beads

Hierarchy, dependencies and what is ready come with it, and so does history. A text file would need all of that rebuilt, and several open sessions would overwrite each other. Eight processes writing to one hub at once, some from another folder, lost nothing in a test.

## One bead for each piece of work

Version 2 also created a bead in the repo and a wait in the hub that pointed at it. The two drifted apart whenever one was closed and the other was not, and the hub could not say where the work stood. Now an agent works in the repo and reports to the hub's bead.

## Why separate waits

A task can wait on several things and several tasks can share one wait. A separate bead gives each wait its own comments, age and outcome. Its label distinguishes it from an ordinary dependency between tasks even if its status changes. A closed task still contributes to Beads' dependent count. Only live edges establish whether a wait is orphaned.

A reference goes on the bead that owns the ID, so a scan matches it to one place. The two built-in label forms above both support lookups. Extra labels need conventions to carry meaning across sessions.

## Entries

The record is a list of comments that is only added to. The opening words give the kind:

| Opening | Written by |
| --- | --- |
| `State:` | A hub session, whenever a task's position changes |
| `News at <time>:` | A scan, or the user's answer to a finding |
| `Agent started (<session>):`, `ready`, `stuck`, `done` | The agent, through `agent.py` |
| `Update sent to <place>:` | A hub session, when the user says so |
| `Earlier text:` | `standup.py shorten`, with the description or notes it replaced |
| `Retracted:` | Undo |
| Anything else | A plain note |

**The state is an entry and not a field.** Replacing a field loses what was there, and two sessions can overwrite each other. Showing the latest entry has neither problem, and a bead's notes keep the context people already put in them.

**Undo adds a comment.** Beads cannot delete one. News from a finding ends with the finding's ID, and a retraction with the same ID hides both. The arrival time of retracted news no longer counts. What the user settled goes back to them after an undo, because a wrong answer usually has a right one. What the scan filed by itself stays undone.

**A report needs an answer.** It keeps the task under "Needs you" until a later `State:` entry, or until the agent works again. An agent that says it is done does not close the task, because only the user knows whether the outcome is reached.

## Ownership and traceability

- **Channel** owns raw threads, messages and tickets.
- **Task or subtask** owns its outcome and the context specific to it. Subtasks rely on parentage for background.
- **Wait** owns blocker context, its reference, expected date and news.

Where understanding a task depends on information kept elsewhere, preserve a path to it through a parent, dependency or reference. Keep short summaries, because a task should make sense when read alone. Do not invent a blocking dependency for navigation, because it changes what can be worked on. Verbal asks and personal decisions need no reference.

## The overview

[The script](../../scripts/standup.py) joins the full open list before it filters deferred work, because a deferred task can still keep a wait alive. Beads can return an expired deferral as ready while its status still says deferred. The blocked view catches subtasks blocked through a parent.

- A task appears once, under the most pressing group that fits.
- A subtask held up only by its parent is left out, because the parent's line already says why.
- Steps that follow another of the user's own tasks are "Later steps" and not waits. Nobody else is holding them up.
- Under "Can work on", a task due within three days comes before a higher priority, because the agent often infers the priority and a near date can't move. Later dates only order tasks of the same priority.
- Fourteen quiet days make a task a candidate for a check-in. That number only fills the list. The agent judges which ones are worth asking about.

Dates use the local calendar day, so a morning deadline does not look late that afternoon. Comments leave a bead's update time unchanged, so activity takes both into account.

## Hub hygiene

`standup.py check` finds structural problems without a model, and the [tidy skill](../../skills/tidy/SKILL.md) reviews meaning from there.

**A long text is replaced by a short one and kept as an entry.** Whoever opens a task reads its whole description and notes, and a scan reads the start of both for every open task. An `Earlier text:` entry is shown as one line with its length, and printed only on request. The script saves the old text before it writes the new one, so a tidy-up can't lose it.

**Steps are for work that can be finished separately.** An agent that picks up a step gets its text and its project's, and only the titles of other steps. Details therefore sit on the step that needs them, and what all steps share sits on the project. An even tree is no goal.

**A merge closes one of two tasks with a `duplicates` link to the other.** Beads carries nothing over by itself, and its `duplicates --auto-merge` finds only identical text, so the agent moves the details first. Findings still waiting for an answer follow the link, because news filed on the closed task would be seen by nobody.
