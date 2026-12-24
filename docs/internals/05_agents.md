# Agents

[work.py](../../scripts/work.py) starts a Claude Code session in a repo, and [agent.py](../../scripts/agent.py) is that session's only way into the hub.

## The task is the link

A hub session is open only while someone types in it, so it cannot be relied on to hear from an agent. The agent writes to the task, and the hub reads the task whenever it is asked something. No message between sessions is needed, and either side can be closed or restarted.

The hub also reads `claude agents --json --all` for what a report cannot say: that a session is working, is waiting for an answer, or stopped without a report. Without that list it relies on reports alone and does not claim that an agent stopped.

The hub links a session as it starts it, so a second hub session does not start another. A session the user opened links itself: every command in it can read `CLAUDE_CODE_SESSION_ID`, the same ID the session list uses. Nothing depends on names or folders.

A session that is still open is where new instructions belong, so `work` points to it. One that has ended is resumed with the user's words, because it knows the work.

## You talk to the agent

The hub hands over the task and steps back. A go-between would lose detail in both directions, and the session is already open in agent view. A session the user opens by hand picks a task up with the same [personal skill](../../skills/setup/assets/standup-task.md), so both ways behave the same, and the second still works where background sessions are turned off.

The skill is installed in the user's home folder because the plugin itself loads only in the hub. It loads when asked for and adds nothing to other sessions but its description.

## What an agent may do

- **To the hub:** read a task, link itself, report, and add a backlog item. `agent.py` offers nothing else. The hub keeps a copy at a fixed path, because a plugin's own path changes with each version and permission rules match the exact text.
- **To the repo:** work in its own worktree and commit. Claude Code tells a background session to push its work and may have it open a pull request. The skill replaces that with leaving both to the user. A permission rule also makes `git push` ask first. It matches the plain command and not every spelling of it, so the instruction is the main protection.

`agent.py` drops every Beads setting it inherits. A repo with its own store would otherwise receive the report.
