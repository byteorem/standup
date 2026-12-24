---
name: tidy
description: Use in a Standup hub when the user asks to audit, review, clean up or tidy their open tasks and waits, or wants two tasks merged, or one shortened or split into steps.
user-invocable: false
---

# Tidy

Find what makes the user's tasks and waits hard to trust, and fix what they approve. Change nothing before that. A request to merge two tasks they name is already approved, so go straight to Merging.

```bash
uv run --script "${CLAUDE_PLUGIN_ROOT}/scripts/standup.py" check
bd list --include-comments --limit 0 --json
```

Read every open task and wait, deferred ones included, with its description, notes and comments. Compare each with the others and not only with its parent, subtasks and waits. Stay inside the hub: no scan, no channels, no repos, no closed tasks. If a gap can be closed only by reading a channel or repo, say so.

## What to look for

- **The same work twice.** Two tasks that one outcome would finish, even when their titles differ or they came from different places. Suggest merging them. Tasks that only share a system, a person or a topic are separate. If you can't tell, ask.
- **Repeated details.** The same detail in several places. Keep it on the item that owns it: a task or subtask owns its outcome and what is particular to it, a wait owns what is known about the blocker, and raw source material stays in its channel. Leave a short summary where a task would not make sense without one, and remove a detail only where a link reaches the place that keeps it.
- **Too much text.** An agent reads a task's whole description and notes each time it opens it, and a scan sees only the first 1,200 characters of each. `check` lists the long ones under `long_texts`. Suggest a short version that holds the outcome, why it matters, and the facts someone needs to act. How it got there, what is already done, and what a step or wait holds can go.
- **Several jobs in one task.** Parts that can each be finished on their own, often at another time or with other people. Suggest a step for each and say which details move to it. What all of them need stays on the project, so that a step makes sense from its own text and the project's. Actions done in one sitting are one task, however many there are, and a tree does not have to be even.
- **Hidden waits.** A task whose text says it is waiting on something outside the user's control. Suggest a separate wait.
- **Broken waits and references,** from `check`: waits that hold nothing up, are deferred or not blocked, or wait on other waits, owed replies without a thread, and one reference in two places. Ask who should own the reference when it isn't clear. Labels that a convention defines are fine. Report a remote warning and leave the remote alone.
- **Missing links.** A thread, ticket or blocker that is only mentioned in the text, and a task whose outcome or reason is unclear. Related tasks need no dependency, and a wait may have no reference.

## Suggest

Give one numbered list, and keep counting if a large hub needs several parts, so that the user can answer "do 1 and 3". Say what is wrong and what you would change in a sentence or two each, and ask a question about one right there, not in a block at the end. For a merge, say which task stays and what it takes over. Where a text gets shorter, show the new text and let it speak for itself. If nothing is worth changing, say that in a line.

## Apply

Make the changes the user approved, and leave the rest exactly as it was. Nothing they wrote may get lost, so write a detail in its new place before you remove it from the old one. Add to notes with `bd update <id> --append-notes`. Whenever a description or notes lose something, replace them with this command. It keeps the old text in the task's history, as one line that opens only when asked for:

```bash
uv run --script "${CLAUDE_PLUGIN_ROOT}/scripts/standup.py" shorten <id> --description "<new text>" --notes "<new text>"
```

Leave out the flag for a text that stays. Comments can't be moved or removed.

To split a task, create each step with `bd create "<title>" --parent <task> --no-inherit-labels --description "<its details>"`, put its waits and references on it if they are only about that step, set the order with `bd dep add <later> <earlier>` where there is one, and shorten the project last.

Then run `check` again. Say what changed, and what is still open.

## Merging

Keep the task an agent is working on, or else the one with more of the record. Before closing the other, give the one that stays everything only the other has:

- its references, `reply` or `watch` label, and details
- the earlier due date and the higher priority
- its waits and its order with other tasks, with `bd dep add`
- its open subtasks, with `bd update <subtask> --parent <kept>`
- what its comments say that still matters, as an entry. Where both have a `State:`, write a new one that covers both.

```bash
bd duplicate <other> --of <kept>
```

This only closes the other task and links the two. It carries nothing over.
