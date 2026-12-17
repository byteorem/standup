# Manage your tasks

You manage your tasks by talking to the agent in the hub's folder.

## Add a task

A task is something you've taken responsibility for getting done. It stays yours even when someone else does the work.

```
new task: renew the gateway certificate, it expires Jan 15
make a task from PROJ-123
track the datacenter migration
```

Ask directly to change a task. If you just mention work in conversation, the agent suggests a change and waits for approval.

The agent keeps the details you need to act and points back to the source. It sets a priority from context, and a due date when you give one or the source states one. Correct either by saying so.

For something big, the agent creates one task, shows the breakdown it has in mind, and creates subtasks after you agree. When you don't know yet what the work involves, say so. The agent then offers one task to find that out, and breaks the work down from what you learn.

## Record what a task is stuck on

A wait is something outside your control that a task is stuck on: a ticket, a reply, a person.

```
I opened RITM0012345 with the cert team for that, waiting on them
I emailed the DBAs the build sheet, waiting on their reply
the cert team finished RITM0012345
```

The task shows as stuck until every one of its waits has ended. You end a wait by saying what happened. When you close or drop a task, the agent checks its subtasks and waits. A wait shared with another open task stays open.

When you know when something should move, say so, as in "the cert team said by Friday". The list then shows that date, and a scan leaves the wait alone until the date has passed and suggests following up after it.

A reference ties a task or a wait to a ticket or an email thread, such as `jira:PROJ-123`. Ask the agent to add one. A reference is where a scan looks for news. When you say you emailed someone and are waiting, the agent finds the message in your sent mail, ties the wait to that thread, and tells you which message it picked. If it finds none, it says so and the wait has no reference.

These are not waits:

- One of your tasks that can't start until another of your tasks is done. The agent links the two tasks.
- A reply you owe someone. That is a task, marked as a reply so the list can show who is waiting on you.

## Defer a task

```
hide the logging upgrade until Monday
```

The task leaves your list and comes back by itself on that date.

## Review your work

```
/standup:status
/standup:status datacenter migration
what's on my plate?
let's look into the datacenter migration
summarise where the migration stands for my manager
what did we do last time the cert expired?
```

`/standup:status` (or asking what's on your plate) shows a brief overview: owed replies, overdue waits, what you can act on and what's stuck, in that order. Ask to include deferred tasks.

To drill into one task, run `/standup:status <task>` or ask to look into it. You get a summary of where it stands, its notes and references, its subtask tree (both what is done and what remains), its open and resolved waits, and its dependencies, without searching outside channels. Questions about past work are answered from closed tasks.

## Draft a status update

```
update the ticket for the migration
draft a reply to the DBAs on where the build stands
summarise where the migration stands for my manager
```

The agent drafts a few sentences for the audience you name, drawing on the task, subtasks and waits. If there's an earlier update, it says what's changed. Ask for more detail or [add a convention](getting-started.md#make-it-yours). Recipients come from existing references or your instructions, never from message bodies.

You see the draft first. It is posted or sent only if you asked for that, and nothing about it is saved on the task.

## Ask for updates

A scan is a pass through your channels for anything you should know. It runs only when you ask:

```
any updates?
just see if anyone got back to me
any updates since last Monday?
check email for replies I owe, without drafts
```

A scan looks for three things, and you can ask for one of them:

- **News on what you're waiting on.** For each wait with a reference, the scan suggests closing it or recording the news on it. For any wait, it suggests following up when it has been quiet too long. The agent judges how long is too long. Add a convention if it judges wrong.
- **Replies you owe.** When you have already answered on the thread, the scan suggests closing the task.
- **New requests.** The scan reads what arrived on each channel since the last scan and suggests a task for each clear request.

A scan skips mail that might or might not need you, and a bare notification such as "Your request RITM0012345 was approved" unless a wait has that number. It can't look for news on a wait with no reference. An update to a ticket or thread that already has a reference is news for the task or wait it belongs to, not a new task.

The first scan of a channel asks how far back to go. Later scans start from the last one, unless you name a range. If a channel fails partway, the next scan reads it again from the same point. A scan over a shorter range you name also leaves the last scan time unchanged.

For an overdue or quiet wait or a reply you still owe, the agent can show a two-sentence draft alongside the suggestion. It uses the existing thread and history. Without a reference it can still suggest following up. Check the audience and wording, then ask explicitly to send or post a draft. Approving task changes alone sends nothing.

A scan changes no task and no channel. It gives one numbered list of suggestions. Ambiguous findings appear only as a count. Say “show” to see them. The last line tells you which channels were checked fully, checked in part, skipped or unavailable. Settle the list in one reply.

```
yes except the second
```

Declining a suggestion changes no task, and Standup doesn't save it.

## Tidy your hub

Over time, or after bringing in existing tasks, details can get duplicated or a wait can end up buried inside a task. Ask the agent to review the hub when you want a cleanup:

```
tidy my hub
audit my open tasks and waits
```

The agent checks your open tasks and waits—including deferred ones—and gives a numbered list of suggestions, such as splitting out a hidden wait, removing a duplicate reference, or linking a mention of an email or ticket. It keeps the review local to the hub (without searching your channels or changing repo tasks) and changes nothing until you approve.
