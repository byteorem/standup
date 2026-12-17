# Read your work in Obsidian

Run `/standup:dashboard setup` in your hub. Open the folder it reports as a
vault in Obsidian. Use a dedicated local folder outside cloud sync. The
dashboard can include sensitive comments, closed work and deferred tasks.

- **My work** shows your open top-level tasks, excluding future deferrals.
  Select a card to read the task, its waits and progress on immediate subtasks.
  **View underlying bead** takes you to the original record.
- **Beads** shows the full hub. Expand a branch with its arrow and select a
  title to read the record. Follow parent, subtask and dependency links. A
  shared wait may appear under several tasks.

If you close the split, press Ctrl+Shift+D (Cmd+Shift+D on Mac) and choose
**Standup**. The optional Homepage community plugin can restore it on startup.

Say “refresh my dashboard” or run `/standup:dashboard refresh` to update both
views. Nothing runs on a schedule. Setup and refresh can send changed task
content, including comments and referenced repo tasks, to Claude for a short
summary. This can use your Claude allowance or incur charges. Check the
underlying bead for details. When a summary is unavailable the card shows
recorded text. Refresh does not check email or other outside channels.

**Make changes in the hub.** Obsidian can still edit local notes, but edits
never change your tasks. Refresh can replace those edits. Keep your own notes
outside the dashboard.
