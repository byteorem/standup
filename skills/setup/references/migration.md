# Move an existing store over

Turn the folder into a hub that follows `assets/STANDUP.md` without losing a task, a wait, or an ID. Work out how the folder was used from what is in it.

If this was a new setup that stopped early, resume the sections of `SKILL.md` that aren't done, without replacing existing files or bringing in the same work twice. If you can't tell whether setup ran here before, ask.

The user approves every change before you make it. Show the changes a chunk at a time, each short enough to read in one go, and wait for an answer to each. Apply a chunk as soon as it is approved, so that stopping partway leaves the store usable.

A migration that stopped early starts here again. Inspect what was already applied first: skip tasks that are already converted, edit existing channel files and conventions in place, and offer only what is unfinished. If a backup from before the migration exists, offer to keep it as it is, because a new sync would replace it with partly migrated data.

1. **Look first, and change nothing.** Check for `bd` and `uv` as in "Create the store", without running `bd init`. Read the tasks, `CLAUDE.md` and any other instruction files, the skills, the scripts, and any remote (`git remote -v`, `bd dolt remote list`). Tell the user in a few lines what is here and which stages are ahead.
2. **Offer a way back.** Do "Backup" now. If the folder is a git repo, also offer to commit its current state, so deleted files can be recovered. Say that a commit protects the files and not the task store, and that without a backup there is no way to restore the store.
3. **Open tasks, one piece of work at a time.** Take each bigger piece of work, or group of related tasks, as one chunk, and split a group that is too long to read. Something stuck on a thing outside the user's control becomes a task and a wait, and the ID of anything outside the hub becomes a reference. Leave closed tasks as they are. Keep the store's ID prefix, because other places may mention those IDs. Leave alone anything the guide has no place for, and list it at the end.
4. **Old skills and scripts.** For each one that the guide or the `scan` skill replaces, or that contradicts the guide, say why and delete it once the user approves. Keep the ones that still fit.
5. **A remote.** The hub's tasks stay on this machine. Name any git or Dolt remote, say why a hub has none, and remove it if the user agrees (`git remote remove <name>`, `bd dolt remote remove <name>`). Removing it unlinks this folder and leaves the remote itself untouched. If the user keeps it, carry on and list it at the end.
6. **Channels and repos.** Do "Channels and repos". Leave repo tasks for "Fold in repo tasks" at the end.
7. **`CLAUDE.md`.** Show which of the old lines would become conventions and which the guide replaces, including the workflow text Beads wrote for a code project. Once approved, write the file as in "Write `CLAUDE.md`", with the kept lines under Conventions, and delete the replaced lines.
8. **Finish.** Do "Mark the hub", "Fold in repo tasks" and "Repo sessions", then "Finish".
