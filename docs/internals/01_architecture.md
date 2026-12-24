# Architecture

The plugin owns shared behavior. The hub owns personal information. Updating the plugin replaces the [guide](../../skills/setup/assets/STANDUP.md), skills and scripts together. Removing it leaves tasks and conventions intact. The first line of the hub's `CLAUDE.md` asks the agent to stop changing tasks if the guide is missing.

## Session context

[The hook](../../hooks/load_guide.py) supplies the guide at session start, resume, compaction and subagent start. It inserts the local date and a quoted script path because injected text cannot rely on plugin variables. It stays silent in a scan's own queries, which have their own instructions.

Project installation keeps the skills out of unrelated code projects. The hook recognizes a finished hub by its Beads store and `.standup/hub.json`. The marker's `layout` number tells it when a hub was made by an earlier version, and setup raises the number once the update is finished.

## Dividing the work

Python does what has one right answer: joining Beads views, sorting the overview, matching references, saving findings, moving beads between stores. The model does what needs judgment: what a message means, what to ask, how to word an update.

| Script | Purpose |
| --- | --- |
| [standup.py](../../scripts/standup.py) | Read the store, sort the overview, show one task, check the hub's structure, and run every other command |
| [scan.py](../../scripts/scan.py) | Read channels and decide what each finding is about. The only script that needs the Claude Agent SDK |
| [attachment.py](../../scripts/attachment.py) | Show one part of an Excel, PDF or text file, for a scan or by itself |
| [findings.py](../../scripts/findings.py) | Keep findings, apply the automatic ones, settle and undo |
| [work.py](../../scripts/work.py) | Start an agent on a task, and install the personal skill |
| [agent.py](../../scripts/agent.py) | What an agent in a repo can do to the hub |
| [move.py](../../scripts/move.py) | Fold repo beads into the hub |
| [page.py](../../scripts/page.py) | Write the overview page |

Simple changes to tasks go straight to `bd` from the guide's commands.

The [overview page](../../scripts/page.py) is one local file with no server, so it can only be read. It is rewritten when the user asks, and after a scan once it exists. It reloads when its tab is looked at again.

## Setup and migration

The hub keeps channels and conventions locally because plugin data can disappear on uninstall. Tasks can contain private details. A fresh hub has no remote and automatic backup is disabled. Beads' code project guidance would encourage pushes and unsolicited tasks, so setup skips agent instructions and supplies a short `.beads/PRIME.md` for any Beads hook.

An interrupted setup can resume by inspecting existing files. An inaccessible channel can be repaired later without blocking use of the hub.

[Migration](../../skills/setup/references/migration.md) of an unrelated Beads store keeps IDs and closed history. Chunked approvals let the user catch a mistaken interpretation before it spreads.

[Folding in repo beads](../../scripts/move.py) takes one approval for the whole list, because approving dozens of plain copies one by one invites clicking through. No transaction spans several stores. So the comment that says where a bead came from is written last, and marks it as complete. Repo beads close only after all of them are. A second run picks up a bead that was begun and finishes it.
