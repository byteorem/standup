---
name: setup
description: Creates a Standup task hub in the current folder, moves an existing Beads store over to one, or connects channels in an existing hub.
disable-model-invocation: true
---

# Set up a Standup hub

This skill creates a hub in the current folder from the files in `assets/`, which sits beside this file. `assets/STANDUP.md` is the hub's guide. The plugin loads it into every session in a finished hub (filling in `{{SCRIPT}}` and `{{TODAY}}` at session start), and during setup it isn't loaded yet, so read it now and follow it whenever you create or change a task here. Before the marker exists use `bd` directly.

Work out which case this is:

- **A hub from Standup 2** (`.beads/` and a `.standup/hub.json` whose `layout` is below 3): do "Finish the update from version 2", then stop.
- **Already a hub** (the same with `layout` 3): offer to add or re-check channels and repos with `/standup:add-channel`, then stop.
- **A hub from an older Standup** (`.beads/` and `STANDUP.md`, no `.standup/hub.json`): do "Update an older hub", then treat it as a hub from Standup 2.
- **A Beads store with neither**: read `references/migration.md` before changing anything.
- **Empty**, or holding only Claude Code settings: go through every section from "Create the store" to "Finish" in order.
- **Anything else**: tell the user what's in the folder and ask whether to make it a hub before going on.

Ask what you need as you reach each step, one or two questions at a time. `bd list` stops at 50 results, so add `--limit 0` wherever you need every task.

## Create the store

Standup needs `bd`, and `uv` to run the plugin's scripts. If either command is missing, stop and say what to install: https://github.com/gastownhall/beads or https://docs.astral.sh/uv/.

```bash
bd init --prefix hub --init-if-missing --skip-agents
```

`--skip-agents` stops Beads writing its own agent instructions, which are for a code project. `bd init` makes the folder a git repo with no remote. Leave it without one, and add no Dolt remote: the hub's tasks stay on this machine.

## Write `CLAUDE.md`

Copy `assets/CLAUDE.md` to `CLAUDE.md` and `assets/PRIME.md` to `.beads/PRIME.md`. After setup, `CLAUDE.md` is the user's file.

## Channels and repos

Ask which channels the user wants, if any. Inspect sibling folders in `../` and offer likely repos by name. For each choice use `/standup:add-channel` (including its repo instructions) now, before the hub marker exists. If needed, read the sibling skill directly. Keep existing files and conventions. Continue after failed checks and list them at the end. Leave Claude Code permissions alone.

## Backup

Turn automatic backup off, whether or not the user wants a backup. Beads turns it on by itself when the folder has a git remote, and a hub backs up only when the user asks.

```bash
bd config set backup.enabled false
```

Then ask for a folder on this machine to keep a backup in, or skip the rest if the user wants none. It must be a local path.

```bash
bd backup init <folder>
bd backup sync
```

Confirm with `bd backup status`.

## Bring in existing tasks

Offer this once, now. Ask whether the user kept tasks somewhere before this hub, and whether to bring in open tasks from the repos just listed. Show a proposal first and create only what the user picks.

- **From an earlier place**, done first: work out how it stores tasks, read it without changing it, and propose what to bring over. Something that was stuck comes over as a task and a wait.
- **From the repos**: that comes after the hub is marked, in "Fold in repo tasks".

## Mark the hub

Copy `assets/hub.json` to `.standup/hub.json`. It marks the folder as a finished hub, so write it after everything above. A setup that stops before it is picked up again as unfinished.

## Fold in repo tasks

The hub keeps one task for each piece of work, wherever the work happens. This moves the open tasks of every connected repo that has a Beads store into the hub.

```bash
uv run --script "${CLAUDE_PLUGIN_ROOT}/scripts/standup.py" move
```

That only lists. Show the user one table for each repo, in words: what joins a task they already have, what becomes a new task or a step under another, and what goes to the backlog. Point out anything in progress, because a session may still be working from it. Ask once whether to move them. They can change it with `--skip`, `--backlog` and `--tasks`, each followed by repo task IDs.

After the yes, run it with the same options and `--apply`. It backs up every store first, moves the details, and closes each repo task with the ID of its hub task. If it stops partway, run it again. Report what moved, anything under `problems`, and where the backup is. The repo's store stays until the user removes it.

## Repo sessions

Explain that Standup can hand tasks to Claude Code sessions in the user's repos, and that this needs one personal skill, `standup-task`, in their home folder. If they agree, run `standup.py install` the same way.

## Finish

Say what was created. List each check that failed, and say whether fixing access is enough or the channel's file still needs a tool or a search filled in. Tell the user to start a new Claude Code session in this folder, which loads the guide. Point them at "Who handles what" and Conventions in `CLAUDE.md`, and at the last section of each channel file, as the places to make the hub theirs. "Who handles what" does the most for scans, so offer to fill it in together now.

## Finish the update from version 2

Tasks, waits and scan times stay as they are. Go through these in order, and skip what is already done.

1. For each file in `channels/` except `repos.md`, add the access list with `/standup:add-channel`. A scan skips a channel until it has one.
2. Do "Fold in repo tasks", if a connected repo has a Beads store.
3. Do "Repo sessions".
4. Add the "Who handles what" and "Update examples" sections of `assets/CLAUDE.md` to the hub's `CLAUDE.md`, above its Conventions, and offer to fill in the first.
5. If `.standup/dashboard.json` exists, say that the Obsidian dashboard is gone and an overview page replaces it. The vault it names is the user's to delete.
6. Copy `assets/hub.json` to `.standup/hub.json`.

## Update an older hub

An older Standup copied the guide, the `scan` skill, and the scan timer into the hub. The plugin now runs its own, and the copies would contradict them. Say what you are about to change, then:

1. Delete `STANDUP.md`, `.claude/skills/scan/`, and `scripts/scan_timer.py`, and any folder that leaves empty.
2. In `CLAUDE.md`, replace the line `@STANDUP.md` with the first line of `assets/CLAUDE.md`. Leave the rest of the file alone.
3. Copy `assets/PRIME.md` to `.beads/PRIME.md`.
4. Do "Finish the update from version 2".
