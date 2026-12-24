# Set up a hub

A hub is a folder that holds your tasks. You create it once, then open Claude Code in that folder whenever you work with your tasks.

## Create the hub

Create an empty folder, and install the plugin for that folder as the [README](../../README.md#install) describes. Then open Claude Code in the folder and run:

```
/standup:setup
```

The folder can have any name. Keep it outside other git repos. Inside one, the hub's files become part of that repo, and that repo may be pushed somewhere.

Setup asks which channels and repos to connect, where to keep an optional local backup, and whether to bring in existing work. Channels are optional, and you can add them later.

When setup finishes, start a new Claude Code session in the folder. The plugin gives the agent its guidance at the start of each session.

Setup ends by listing anything you need to fix. If it couldn't record how to reach a channel, fix the cause, then run `/standup:add-channel` to re-check it.

## Bring in existing work

In an empty folder, setup offers once to bring in tasks you already have. It shows a proposal and creates only what you pick.

- **From a place you kept tasks before.** Setup reads it without changing it. Something that was stuck comes over as a task and a wait.
- **From your repos.** If a repo has its own Beads store, setup lists its open tasks and where each would go. After one yes it backs up every store, moves them, and closes the ones in the repo with a pointer to the hub. The repo's store stays until you remove it.

## Move an existing Beads store over

If you already keep tasks in a folder with a Beads store, install the plugin for that folder and run `/standup:setup` in it. Setup turns it into a hub and keeps your tasks. It shows each change before making it, a chunk at a time, and you approve, change, or skip each chunk.

- **A way back.** Setup first offers to back up the store, and to commit the folder's files if the folder is a git repo. If you decline both, a change can't be undone.
- **Open tasks.** Setup rewrites them one piece of work at a time. Something that was stuck becomes a task and a wait, and ticket numbers and email threads become references. Closed tasks and task IDs stay as they are.
- **Old skills, scripts, and instructions.** Setup deletes the ones Standup replaces after you approve each, and shows which lines of your old `CLAUDE.md` it would keep as conventions.
- **Remotes.** Standup doesn't add a remote or push. Setup asks whether to unlink a git or Dolt remote the folder already has. You can keep it, and unlinking deletes nothing on the remote.
- **Channels and repos.** Setup connects them as in a new hub, and offers to move in open tasks from your repos.

Approved changes stay applied. If you stop before setup finishes, run it again to re-enter the migration.

## Make it yours

The hub's `CLAUDE.md` is yours, and the agent reads it in every session. Keep its first line, which tells the agent what to do when the plugin isn't running. Write your rules under Conventions in plain words, or ask the agent to add one:

```markdown
## Conventions

- Anything from my manager is high priority.
- Keep ticket updates to two or three sentences.
```

Each channel file has a section for [your own notes](channels.md#your-notes). For a routine you repeat, such as a weekly review, add a skill of your own to the hub's `.claude/skills/` folder.

Two more sections help a lot. "Who handles what" tells a scan what is yours, and "Update examples" shows how you write.

A convention overrides Standup's guidance, with one exception. Your tasks stay on this machine, and Standup writes to nothing outside the hub.

## Update the hub

Update the plugin, and every hub uses the new version from its next session. Your tasks, `CLAUDE.md`, and channel files are never changed by an update.

### From version 2

Open a session in the hub and run `/standup:setup` once. It goes through these with you:

- **What a scan may read.** Each channel gets a list you approve. Until then, a scan skips that channel.
- **Tasks in your repos.** Work used to have a task in the hub and another in the repo. Now there is one, in the hub, and setup offers to move the open ones over in one step.
- **Agents.** Setup offers the small skill that lets sessions in your repos report on tasks.
- **The dashboard.** An overview page in your browser replaces the Obsidian dashboard. Your vault stays until you delete it.

Tasks, waits, conventions and scan times carry over. `/standup:repo` is gone. Ask what your agents are doing instead.

A hub made with Standup 0.1 has its own copies of Standup's files. The agent tells you to run `/standup:setup` there once, which removes them.

If you disable or uninstall the plugin, your tasks stay in the folder, and the agent stops working on them until the plugin is back.

## Back up

Setup takes the first backup when you give it a folder. After that, say "back up" to take another. Nothing is backed up automatically. To set one up later, ask the agent and name a folder on your machine. The agent restores from a backup only when you ask.
