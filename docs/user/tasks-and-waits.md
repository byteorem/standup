# Manage your tasks

You manage your tasks by talking to the agent in the hub's folder. A task can come from anywhere: a ticket, an email, a chat, or something you noticed.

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

The task shows under "Waiting on others" until every one of its waits has ended. You end a wait by saying what happened. When you close or drop a task, the agent checks its subtasks and waits. A wait shared with another open task stays open.

When you know when something should move, say so, as in "the cert team said by Friday". The list then shows that date, and after it the wait moves to "Needs you".

A reference ties a task or a wait to a ticket or an email thread, such as `jira:PROJ-123`. Ask the agent to add one. A reference is where a scan looks for news. When you say you emailed someone and are waiting, the agent finds the message in your sent mail, ties the wait to that thread, and tells you which message it picked. If it finds none, it says so and the wait has no reference.

These are not waits:

- One of your tasks that can't start until another of your tasks is done. The agent links the two tasks.
- A reply you owe someone. That is a task, marked as a reply so the list can show who is waiting on you.

## Keep an eye on something

```
Alex is probably handling this one, just watch it
```

A watched task sits at the bottom of your overview. If nobody has answered after a while, the agent brings it up.

## Save something for later

```
hide the logging upgrade until Monday
put "cache the user lookup" in the backlog for web
```

A hidden task comes back by itself on its date. The backlog is for things nobody asked for. It appears only when you ask for it.

## Review your work

```
/standup:status
what's on my plate?
what's in the backlog?
```

The overview shows everything open, in this order:

- **Needs you.** Overdue work, replies you owe, waits past their expected date, and agents that are ready for review or stuck.
- **Can work on.** Tasks nothing is holding up. What is due within three days comes first, and then the rest by priority.
- **Waiting on others.** What each one waits for, and for how long.
- **Later steps.** Tasks that come after another of yours.
- **Just watching.**

Below that it counts what the last scan found that you haven't looked at, and what hasn't moved for two weeks. Say "go through them", and the agent asks about each one: keep it, chase someone, hide it, or close it.

Say "open my overview page" to read the same thing in a browser. It is a local file that you can only read. It updates after each scan, or when you ask.

## Come back to a task

```
where did I leave off with the migration?
let's look into the datacenter migration
what did we do last time the cert expired?
```

You get where it stands, what is next, who you are waiting on, its steps and its history. The agent writes this down as you go. When you tell it "I emailed the DBAs the build sheet", the task says so. It doesn't know about work you never mention.

You can have several sessions open in the hub. They all use the same tasks, so when one gets long, start another and name the task.

## Draft a status update or a nudge

```
draft an update for PROJ-123
summarise where the migration stands for my manager
write Sam a nudge about the capacity numbers
```

The agent writes a few sentences for the audience you name and shows them to you. It never sends or posts them. Copy the text, or ask Claude to post it with a tool you already have. Say when it went out, and the next update starts from there.

Paste one or two updates you have written under "Update examples" in the hub's `CLAUDE.md`, and drafts will sound more like you.

## Scan for news

```
scan
any updates since last Monday?
just check if anyone got back to me
```

A scan reads your channels, works out what each message has to do with your tasks, and saves what it finds. It runs only when you ask. The first scan of a channel asks how far back to go. Later ones start from the last.

**It files two things by itself:** news on a thread or ticket that is already on one of your tasks, and a task for each ticket newly assigned to you. It lists them first, so you can say "undo f12".

**It asks about everything else,** one at a time. Each question shows what arrived, why it is shown, and a suggestion. "Exact match" means the thread or ticket was already on the task. "My guess" means the agent worked it out, so check it. You can ask for more context or type your own answer:

```
that belongs to the billing export
not mine, Alex handles those
I'll answer that now
```

You can stop at any point. What you haven't answered is there next time.

When you confirm a guess, the thread is tied to that task, and the next message on it is an exact match. When you correct the agent, it offers to remember that. "Who handles what" in the hub's `CLAUDE.md` is where that goes, and filling it in early helps the most.

A scan ends by naming any channel it couldn't read fully. It reads the same range again next time. For waits that have gone quiet or are overdue, it can show a short follow-up for you to send.

A scan only reads. It cannot change your mail or tickets.

## Tidy your hub

Over time, or after bringing in existing tasks, details can get duplicated or a wait can end up buried inside a task. Ask the agent to review the hub when you want a cleanup:

```
tidy my hub
audit my open tasks and waits
the two certificate tasks are the same, merge them
```

The agent reads your open tasks and waits, including deferred ones, and gives a numbered list of suggestions. It looks for:

- two tasks that are the same work
- details repeated in several places
- tasks with so much text that the important part is buried
- one task that is really several jobs, which can become steps under it
- waits hidden inside a task, and waits that no longer hold anything up
- a ticket or thread that is on two tasks, or only mentioned in the text

Nothing changes until you answer, and you can pick: "do 1 and 3, leave the rest". When two tasks are merged, one stays and takes over the other's details, dates, waits and subtasks. The other is closed and linked to it, so you can still look it up. When a text is shortened, you see the new version first, and the old one stays in the task's history. Ask for "the earlier text" to read it. The review stays inside the hub and reads no email or tickets.
