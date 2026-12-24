---
name: work
description: Use in a Standup hub when the user wants an agent to start, continue or check work on a task in one of their repos ("start the login fix in web", "have someone look into the export", "how is that agent doing").
argument-hint: "<task> [in <repo>]"
---

# Work

Hand a task to a Claude Code session in the repo where the work happens. The user talks to that session directly from then on.

If the work has no task yet, create one first. If the task says too little for someone who wasn't in this conversation, add what you know to its description before you start.

```bash
uv run --script "${CLAUDE_PLUGIN_ROOT}/scripts/standup.py" work "<task ID or title>" --repo <name> --words "<what the user asked for>"
```

Pass the user's request in their own words, with any limit they gave, such as "don't change anything yet". Do not show it to them first. Take the repo from the task or from `channels/repos.md`, and ask when more than one fits.

- **Started:** say which repo, and that it is in agent view under the task's name.
- **`already`:** a session is open on this task. Say what it is doing and how to open it, and that new instructions go in there. Start another only when the user wants one, with `--again`.
- **`resumed`:** the earlier session had ended, and it continues with the user's words. It is in agent view again.
- **The skill is not installed:** explain that it adds one personal skill, `standup-task`, so that sessions in any repo can pick up and report on tasks. If the user agrees, run `standup.py install` the same way and try again.
- **Workspace not trusted:** the user opens Claude Code in that repo once and accepts the prompt.
- **Sessions can't be started here:** the user opens Claude Code in the repo and says "pick up <task>". It works the same way.

To check on an agent, use `/standup:status <task>`. Read `claude logs <id>` only when the user wants more than its report. To pass something on, tell the user to say it in that session.
