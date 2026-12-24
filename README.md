# standup

> A personal task hub you keep by talking to Claude Code

Standup is a Claude Code plugin that turns a folder into the place you run your work from. It keeps your tasks and what each one is waiting on, reads your email and tickets for news, and starts agents in your repos on the tasks you hand them.

Your tasks stay on your machine. Standup never sends, drafts or posts anything. It shows you the text.

## Requirements

- [Claude Code](https://claude.com/claude-code)
- [Beads](https://github.com/gastownhall/beads) 1.4 or later, which stores the tasks
- [uv](https://docs.astral.sh/uv/), which runs the plugin's scripts
- Optional access to [channels](docs/user/channels.md) through MCP tools, a CLI, notifications or a local script

## Install

Install the plugin for the hub's folder only. Create an empty folder, and from inside it run:

```sh
claude plugin marketplace add byteorem/standup
claude plugin install standup@standup --scope project
```

## Usage

Open Claude Code in that folder and run setup once:

```
/standup:setup
```

After that, open Claude Code in that folder and talk to it:

```
new task: renew the gateway certificate, it expires Jan 15
I opened RITM0012345 with the cert team for that, waiting on them
scan
what's on my plate?
start the login fix in web
where did I leave off with the migration?
draft an update for PROJ-123
```

- **`/standup:scan`** reads your channels. It files news on the tasks it belongs to, lists what it filed so you can undo it, and goes through the rest with you one at a time.
- **`/standup:status`** shows what needs you, what you can work on, and what you are waiting for. Name a task to see its steps and where you left off.
- **`/standup:work`** starts an agent on a task in one of your repos. You talk to it in its own session, and it reports back on the task.

Say "open my overview page" for the same picture in a browser.

## Updating from version 2

Update the plugin, restart Claude Code in the hub, and run `/standup:setup`. It gives each channel a list of what a scan may read, and offers to move open tasks from your repos' Beads stores into the hub. Your tasks, conventions and scan times stay. See [what changes](docs/user/getting-started.md#update-the-hub).

## Docs

- [Set up a hub](docs/user/getting-started.md), [manage your tasks](docs/user/tasks-and-waits.md), [connect channels](docs/user/channels.md), and [hand work to agents](docs/user/agents.md)
- [The design](docs/README.md#working-on-standup) and the reason for each decision
