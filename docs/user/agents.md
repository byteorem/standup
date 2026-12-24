# Hand work to agents

When a task needs code changes, Standup can start a Claude Code session in the right repo. You talk to that session directly, and the results come back to the task.

## Start one

```
start the login fix in web
have someone look into why the export stalls, don't change anything yet
```

Say it the way you would say it to the agent. Standup passes on your words and what the task holds. The session appears in agent view (`claude agents`) under the task's name.

The first time, Standup asks to install a small personal skill, `standup-task`, in your home folder. Sessions in your repos use it to pick up tasks and report. Claude Code also needs you to have opened each repo once and trusted it.

## Work with it

Open the session from agent view and talk to it whenever you like. You can check on it, change direction, or answer its questions there.

The agent works in its own worktree and commits there. It leaves pushing and pull requests to you, and does them only when you tell it to in its session.

It adds a short report to the task when the work is ready for review, when it is stuck, and when it is done. You see that in the hub the next time you ask:

```
what's on my plate?
how is the login fix going?
```

The task stays under "Needs you" until you say what you think of the report. A report never closes a task. You do.

## Start from the repo

You can also open Claude Code in a repo yourself:

```
pick up the login task
```

It gets the same context and reports the same way. Work you don't need a record of needs no task.

## Save something for later

When you notice something worth fixing while you work on something else, say so in whichever session you are in:

```
put this in the backlog
```

The backlog stays out of your overview. Ask "what's in the backlog?" in the hub to see it.
