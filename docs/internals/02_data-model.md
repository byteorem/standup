# Data model

The task store is [Beads](https://github.com/gastownhall/beads) (`bd`). The agent runs `bd` itself, and Standup adds no code between the two.

| Term | Stored as |
| --- | --- |
| Task | One bead in the hub's store |
| Wait | One bead labelled `wait`, set to blocked, that its task depends on |
| Snooze | Beads' `defer` on the task's bead |
| Due date, priority | Beads' own fields on the task's bead |
| Reference | A label on the bead, written `<name>:<ID>` |
| Repo task | One bead in a repo's store |
| Suggestion | Nothing. It exists only in the conversation. |

The guide has the commands and the rules for each.

## A wait is a bead of its own

A task depends on each of its waits, and a wait carries its own reference when it has one:

```mermaid
flowchart LR
    task["Task<br/>Renew the gateway certificate"]
    w1["Wait<br/>Waiting on RITM0012345 (cert team)"]
    w2["Wait<br/>Waiting on the DBAs' reply"]
    t1(["ServiceNow ticket"])
    t2(["Email thread"])

    task -- "depends on" --> w1
    task -- "depends on" --> w2
    w1 -. "servicenow:RITM0012345" .-> t1
    w2 -. "email:AAQkAGI2..." .-> t2
```

A wait could have been a status or a note on its task. As a separate bead, Beads does the rest:

- The task shows as blocked while any wait is open, and becomes ready by itself when the last one closes.
- The wait has its own comments and age, which a [scan](03_scan.md) uses to tell old news from new.
- Closing a wait with a reason records how it ended.

The `wait` label is how a scan finds every wait with one command, so a plain dependency between two of the user's tasks never gets it.

## A reference is a label

A reference goes on the bead that owns the ID, so a scan doesn't look up the same thing on both a task and its wait.

The name in a reference is the channel's file name. A repo task is the exception: its reference uses the repo's name, which says which store the task is in. That is why a repo's name can't also be a channel's name.
