# standup

> A personal task hub you keep by talking to Claude Code

Standup is a Claude Code plugin that turns a folder into a task hub. The agent keeps your tasks, what each one is waiting on, and the email threads, tickets, and repo work they're tied to.

Nothing happens on a schedule. Standup acts on direct requests, waits for approval on suggestions and writes to channels only when asked. Your tasks stay local.

## Requirements

- [Claude Code](https://claude.com/claude-code)
- [Beads](https://github.com/gastownhall/beads), which stores the tasks
- [uv](https://docs.astral.sh/uv/), which runs the plugin scripts and installs `claude-agent-sdk` automatically for [scans](scripts/scan.py)
- Optional access to [channels](docs/user/channels.md) through a CLI, MCP tools, notifications or a local script

## Install

Install the plugin for the hub's folder only. Create an empty folder, and from inside it run:

```sh
claude plugin marketplace add byteorem/standup
claude plugin install standup@standup --scope project
```

Without `--scope project`, the plugin loads in every folder, where its `scan` skill has nothing to do.

## Usage

Open Claude Code in that folder and run setup once:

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

Scans read channels in parallel and can draft follow-ups for quiet or overdue waits and replies you owe. Review the wording and audience before asking to send. The [scan's read-only tool checks](docs/internals/03_scan.md#read-only-access) restrict which commands and MCP tools it can use.

In a folder that already has a Beads store, setup [moves your tasks over](docs/user/getting-started.md#move-an-existing-beads-store-over) and asks before each change. Use `/standup:add-channel` anytime to add or re-check a connection. Setup can discover repos next to the hub.

Ask “what are my agents working on?” or run [`/standup:repo`](docs/user/channels.md#repos) for a read-only look across connected repos.

For a read-only [Obsidian dashboard](docs/user/dashboard.md), run `/standup:dashboard setup`. Say “refresh my dashboard” to update the cards and the full Beads tree. Claude can summarize changed tasks.

## Updating to v2

Update the plugin and restart Claude Code. Existing hubs keep their channels, tasks, scan history and permission rules. Standup leaves Claude Code permissions to you. See [migration notes](docs/user/getting-started.md#update-the-hub).

## Docs

- [Set up a hub](docs/user/getting-started.md), [manage your tasks](docs/user/tasks-and-waits.md), and [connect channels](docs/user/channels.md)
- [The design](docs/README.md#working-on-standup) and the reason for each decision
