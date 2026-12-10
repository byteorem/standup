---
name: setup
description: Creates a Standup task hub in the current folder, moves an existing Beads store over to one, or updates the files Standup ships in a folder that is already a hub.
disable-model-invocation: true
---

# Set up a Standup hub

This skill creates a hub in the current folder from the files in `assets/`, which sits beside this file. `assets/STANDUP.md` is the hub's guide. Follow it whenever you create or change a task here.

Work out which case this is:

- **Already a hub** (the folder has `.beads/` and `STANDUP.md`): do only "Copy what Standup ships", say what was replaced, and stop.
- **A Beads store but no `STANDUP.md`**: read `references/migration.md` before changing anything.
- **Empty**: go through every section below in order.
- **Anything else**: tell the user what's in the folder and ask whether to make it a hub before going on.

Ask what you need as you reach each step, one or two questions at a time. `bd list` stops at 50 results, so add `--limit 0` wherever you need every task.

## Create the store

Standup needs `bd` 1.3.4 or later. If `bd --version` shows it is missing or older, stop and say what to install: https://github.com/gastownhall/beads.

```bash
bd init --prefix hub --init-if-missing
```

`bd init` makes the folder a git repo with no remote. Leave it without one, and add no Dolt remote: the hub's tasks stay on this machine.

## Write `CLAUDE.md`

`bd init` wrote a `CLAUDE.md`. Put the contents of `assets/CLAUDE.md` at the very top of it and keep everything Beads wrote below. An update never touches this file.

## Channels

Ask whether the user wants either shipped channel, email or Jira. For each one, copy its template from `assets/channels/` to `channels/`, try the channel, and replace the template's setup comment with what worked. When a check fails, write the file anyway, note in it what is still missing, and carry on. Leave the last section of each file as it is, for the user.

**Email.** The connection is an Outlook MCP server the user already has. Find its tools in this session. If there are none, say the server has to be available to Claude Code in this folder. The hub needs these five things from it, so try each against something the user names and write down the tool for each:

- **Search**: messages that contain a piece of text, newest first, covering sent mail as well as received.
- **Recent**: messages that reached the Inbox since a given time, a page at a time, with the sender, time, subject, and a short preview of each and no body.
- **Thread**: every message in a conversation, given its conversation ID.
- **Message**: one message, given its ID, with its conversation ID, sender, time, subject, attachment names, and body as plain text.
- **Attachments**: save one message's attachments to a folder and return the paths.

Every email reference is built on the conversation ID, so check it two ways: that the tools return one, and that it stays the same after a message moves to another folder. Ask the user to move a message for that check, and move none yourself. Report anything missing as something to add to the server.

**Jira.** The connection is Atlassian's Claude Code plugin. Read a ticket the user names, then find the search that returns tickets assigned to the user that changed since a given time, and write that search into the file.

## Repos

Copy `assets/channels/repos.md` to `channels/repos.md`. Ask which repos to list, and add each as the guide's "Channels" section says. If a folder has no Beads store, say so and leave it out.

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

Offer this once, now. Ask whether the user kept tasks somewhere before this hub, and whether to bring in open tasks from the repos just listed. In both cases show a proposal first and create only what the user picks.

- **From an earlier place**, done first: work out how it stores tasks, read it without changing it, and propose what to bring over. Something that was stuck comes over as a task and a wait.
- **From the repos**: read each repo's open tasks, leave out any the hub already references, and group the rest by the outcome they serve, under the tasks brought over above where they belong. Each group picked becomes a hub task with one wait per repo task. Leave the repo tasks unchanged.

## Copy what Standup ships

Copy these three in this order, replacing any that exist:

| From `assets/` | To the hub |
| --- | --- |
| `skills/scan/SKILL.md` | `.claude/skills/scan/SKILL.md` |
| `scripts/scan_timer.py` | `scripts/scan_timer.py` |
| `STANDUP.md` | `STANDUP.md` |

`STANDUP.md` marks the folder as a finished hub, so write it only after the other two copies succeed. A setup that stops before it is picked up again as unfinished.

## Finish

Say what was created. List each check that failed, and say whether fixing access is enough or the channel's file still needs a tool or a search filled in. Tell the user to open Claude Code in this folder to start, and point them at the Conventions section of `CLAUDE.md` and the last section of each channel file as the places to make the hub theirs.
