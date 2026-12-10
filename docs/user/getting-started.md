# Set up a hub

A hub is a folder that holds your tasks. You create it once, then open Claude Code in that folder whenever you work with your tasks.

## Create the hub

Install the plugin and what it needs, as the [README](../../README.md#requirements) describes. Then open Claude Code in an empty folder and run:

```
/standup:setup
```

The folder can have any name. Keep it outside other git repos. Inside one, the hub's files become part of that repo, and that repo may be pushed somewhere.

Setup asks which channels and repos to connect, where to keep an optional local backup, and whether to bring in existing work. Channels are optional, and you can add them later.

Setup ends by listing anything you need to fix. If it couldn't record how to reach a channel, fix the cause, then ask the agent in the hub to check the connection and update the channel's file.

## Bring in existing work

In an empty folder, setup offers once to bring in tasks you already have. It shows a proposal and creates only what you pick.

- **From a place you kept tasks before.** Setup reads it without changing it. Something that was stuck comes over as a task and a wait.
- **From your repos.** Setup groups each repo's open tasks by the outcome they serve. Each group you pick becomes a task in the hub, with a wait for each repo task. The repo tasks are not changed.

## Move an existing Beads store over

If you already keep tasks in a folder with a Beads store, run `/standup:setup` in that folder. Setup turns it into a hub and keeps your tasks. It shows each change before making it, a chunk at a time, and you approve, change, or skip each chunk.

- **A way back.** Setup first offers to back up the store, and to commit the folder's files if the folder is a git repo. If you decline both, a change can't be undone.
- **Open tasks.** Setup rewrites them one piece of work at a time. Something that was stuck becomes a task and a wait, and ticket numbers and email threads become references. Closed tasks and task IDs stay as they are.
- **Old skills, scripts, and instructions.** Setup deletes the ones Standup replaces after you approve each, and shows which lines of your old `CLAUDE.md` it would keep as conventions.
- **Remotes.** Standup doesn't add a remote or push. Setup asks whether to unlink a git or Dolt remote the folder already has. You can keep it, and unlinking deletes nothing on the remote.
- **Channels and repos.** Setup connects them as in a new hub, and offers to bring in open tasks from your repos.

Approved changes stay applied. If you stop before setup finishes, run it again to re-enter the migration.

## Make it yours

The Conventions section of the hub's `CLAUDE.md` is yours, and the agent reads it in every session. Write your rules in plain words, or ask the agent to add one:

```markdown
## Conventions

- Anything from my manager is high priority.
- Keep ticket updates to two or three sentences.
```

Each channel file has a section for [your own notes](channels.md#your-notes). For a routine you repeat, such as a weekly review, add a skill of your own to the hub's `.claude/skills/` folder.

Don't edit `STANDUP.md`, the `scan` skill, or the scan timer, because an update replaces them.

## Update the hub

A plugin update doesn't reach a hub by itself. Run `/standup:setup` again in the hub. It replaces the files Standup ships and leaves your tasks, `CLAUDE.md`, and channel files alone.

The hub keeps working if you disable or uninstall the plugin.

## Back up

Setup takes the first backup when you give it a folder. After that, say "back up" to take another. Nothing is backed up automatically. To set one up later, ask the agent and name a folder on your machine. The agent restores from a backup only when you ask.
