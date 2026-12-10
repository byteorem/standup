# Manage your tasks

You manage your tasks by talking to the agent in the hub's folder.

## Add a task

A task is something you've taken responsibility for getting done. It stays yours even when someone else does the work.

```
new task: renew the gateway certificate, it expires Jan 15
make a task from PROJ-123
track the datacenter migration
```

The agent keeps the details you need to act and points back to the source. It sets a priority from context, and a due date when you give one or the source states one. Correct either by saying so.

For something big, the agent creates one task, shows the breakdown it has in mind, and creates the rest after you agree.

## Record what a task is stuck on

A wait is something outside your control that a task is stuck on: a ticket, a reply, a person.

```
I opened RITM0012345 with the cert team for that, waiting on them
I emailed the DBAs the build sheet, waiting on their reply
the cert team finished RITM0012345
```

The task shows as stuck until every one of its waits has ended. You end a wait by saying what happened.

A reference ties a task or a wait to a ticket or an email thread, such as `jira:PROJ-123`. Ask the agent to add one. A reference is where a scan looks for news. When you say you emailed someone and are waiting, the agent finds the message in your sent mail, ties the wait to that thread, and tells you which message it picked. If it finds none, it says so and the wait has no reference.

These are not waits:

- One of your tasks that can't start until another of your tasks is done. The agent links the two tasks.
- A reply you owe someone. That is a task.

## Hide a task until later

```
hide the logging upgrade until Monday
```

The task leaves your list and comes back by itself on that date.

## Review your work

```
what's on my plate?
summarise where the migration stands for my manager
what did we do last time the cert expired?
```

The list leads with what you can act on, then what's stuck and what each is waiting on. Hidden tasks are left out. A write-up goes nowhere unless you ask. Questions about past work are answered from closed tasks.

## Ask for updates

A scan is a pass through your channels for anything you should know. It runs only when you ask:

```
any updates?
just see if anyone got back to me
any updates since last Monday?
```

A scan looks for two things, and you can ask for one of them:

- **News on what you're waiting on.** For each wait with a reference, the scan suggests closing it, recording the news on it, or following up when it has been quiet too long. The agent judges how long is too long. Add a convention if it judges wrong.
- **New requests.** The scan reads what arrived on each channel since the last scan and suggests a task for each clear request.

A scan skips mail that might or might not need you, and a bare notification such as "Your request RITM0012345 was approved" unless a wait has that number. It can't check a wait with no reference. An update to a ticket or thread that already has a reference is news for the task or wait it belongs to, not a new task.

The first scan of a channel asks how far back to go. Later scans start from the last one, unless you name a range. If a channel fails partway, the next scan reads it again from the same point. A scan over a shorter range you name also leaves the last scan time unchanged.

A scan changes no task and no channel. It ends with one numbered list of suggestions, and you settle them in one reply:

```
yes except the second
```

Declining a suggestion changes no task, and Standup doesn't save it.
