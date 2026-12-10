# standup

> A personal task hub you keep by talking to Claude Code

Standup is a Claude Code plugin that turns a folder into a task hub. The agent keeps your tasks, what each one is waiting on, and the email threads, tickets, and repo work they're tied to.

Nothing happens on a schedule. You approve every suggested change and every write to a channel, and Standup pushes your tasks nowhere.

## Requirements

- [Claude Code](https://claude.com/claude-code)
- [Beads](https://github.com/gastownhall/beads) 1.3.4 or later, which stores the tasks
- [uv](https://docs.astral.sh/uv/), which runs the one script
- Optional, for the channels you want: an Outlook MCP server for email, Atlassian's Claude Code plugin for Jira

## Install

```sh
claude plugin marketplace add byteorem/standup
claude plugin install standup@standup
```

## Usage

Open Claude Code in an empty folder and run setup once:

```
/standup:setup
```

After that, open Claude Code in that folder and talk to it:

```
new task: renew the gateway certificate, it expires Jan 15
I opened RITM0012345 with the cert team for that, waiting on them
what's on my plate?
any updates?
```

The second line records a wait, which is something outside your control that a task is stuck on. "Any updates?" runs a scan: the agent looks through your channels for news on your waits and for new requests, then lists what it suggests.

In a folder that already has a Beads store, setup [moves your tasks over](docs/user/getting-started.md#move-an-existing-beads-store-over) and asks before each change. Run setup again in a hub to update the files Standup ships.

## Docs

- [Set up a hub](docs/user/getting-started.md), [manage your tasks](docs/user/tasks-and-waits.md), and [connect channels](docs/user/channels.md)
- [The design](docs/README.md#working-on-standup) and the reason for each decision
