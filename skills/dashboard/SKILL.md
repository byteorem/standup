---
name: dashboard
description: Set up or refresh both views of a Standup hub in a dedicated local Obsidian vault. Use for "update my dashboard" or "refresh my dashboard".
argument-hint: "setup | refresh"
---

# Dashboard

Use setup for an explicit first setup. Otherwise refresh. Run in a finished hub.
Both actions read Beads and may send changed task trees and referenced repo task
content to Haiku for summaries. Never import vault edits, modify tasks, run a
scan or change any other vault.

## Setup

Explain that the dashboard is a disposable local copy and that summaries use
Claude. Use the default sibling folder or a requested empty local folder
(`--vault "<path>"` after setup). Keep it out of synced folders.

```bash
uv run --script "${CLAUDE_PLUGIN_ROOT}/scripts/dashboard.py" setup
```

Have the user open the returned folder as a vault in Obsidian the first time.
The saved Standup workspace provides the split. If needed, load it with
Ctrl+Shift+D (Cmd+Shift+D on Mac).

For automatic restoration, offer Homepage. With permission to enable community
plugins in this dedicated vault, verify its path with `obsidian vaults verbose`
and use the exact unique vault name with
`obsidian vault="<name>" plugin:install id=homepage enable`. Check that Homepage
is enabled. If the CLI is unavailable or Restricted Mode prevents enabling it,
explain how to enable Homepage in this vault's Community plugins settings.
Setup has already configured the Standup workspace as its homepage.

## Refresh

```bash
uv run --script "${CLAUDE_PLUGIN_ROOT}/scripts/dashboard.py" refresh
```

Report the task and record counts and any warnings for either action. If setup
is missing, offer it. Do not repair missing information by guessing or using
an old dashboard as a source.
