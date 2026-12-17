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
- **From your repos.** Setup groups each repo's open tasks by the outcome they serve. Each group you pick becomes a task in the hub, with a wait for each repo task. The repo tasks are not changed.

## Move an existing Beads store over

If you already keep tasks in a folder with a Beads store, install the plugin for that folder and run `/standup:setup` in it. Setup turns it into a hub and keeps your tasks. It shows each change before making it, a chunk at a time, and you approve, change, or skip each chunk.

- **A way back.** Setup first offers to back up the store, and to commit the folder's files if the folder is a git repo. If you decline both, a change can't be undone.
- **Open tasks.** Setup rewrites them one piece of work at a time. Something that was stuck becomes a task and a wait, and ticket numbers and email threads become references. Closed tasks and task IDs stay as they are.
- **Old skills, scripts, and instructions.** Setup deletes the ones Standup replaces after you approve each, and shows which lines of your old `CLAUDE.md` it would keep as conventions.
- **Remotes.** Standup doesn't add a remote or push. Setup asks whether to unlink a git or Dolt remote the folder already has. You can keep it, and unlinking deletes nothing on the remote.
- **Channels and repos.** Setup connects them as in a new hub, and offers to bring in open tasks from your repos.

Approved changes stay applied. If you stop before setup finishes, run it again to re-enter the migration.

## Make it yours

The hub's `CLAUDE.md` is yours, and the agent reads it in every session. Keep its first line, which tells the agent what to do when the plugin isn't running. Write your rules under Conventions in plain words, or ask the agent to add one:

```markdown
## Conventions

- Use Sonnet for email scans.
- Anything from my manager is high priority.
- Keep ticket updates to two or three sentences.
```

Each channel file has a section for [your own notes](channels.md#your-notes). For a routine you repeat, such as a weekly review, add a skill of your own to the hub's `.claude/skills/` folder.

A convention overrides Standup's guidance, with one exception. Direct requests take effect immediately. Suggestions still need approval, channel writes still require your request and your tasks stay local.

## Update the hub

Update the plugin, and every hub uses the new version from its next session. Your tasks, `CLAUDE.md`, and channel files are never changed by an update.

For v2, existing scan times and channel preferences carry over. Run `/standup:add-channel` if an older connection needs a fresh check. Earlier versions may have set Claude Code to ask before channel writes. Those rules remain until you change them. For fewer prompts during scans, consider allowing specific read tools for message search, thread lookup and ticket reads. Keep control of write tools separately.

A hub made with Standup 0.1 has its own copies of Standup's files. The agent tells you to run `/standup:setup` there once, which removes them.

If you disable or uninstall the plugin, your tasks stay in the folder, and the agent stops working on them until the plugin is back.

## Back up

Setup takes the first backup when you give it a folder. After that, say "back up" to take another. Nothing is backed up automatically. To set one up later, ask the agent and name a folder on your machine. The agent restores from a backup only when you ask.
