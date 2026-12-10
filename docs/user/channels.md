# Channels

A channel is a place outside the hub that holds information about your work: email, a ticket system, your repos. Each channel is one file in the hub's `channels/` folder, which says in plain words how to reach it and how to find what's new on it. Setup creates a file for each channel you choose, and one that lists your repos.

The hub reads a channel freely. It writes to one only when you ask.

## Email

To use the email channel, connect an Outlook MCP server to Claude Code before setup. Setup checks whether the server can search mail, list recent messages, open a thread or a message, and save attachments. It tells you what is missing, and you add that to the server.

The hub points to a thread and never copies mail into a task. It saves attachments only when you ask. By default a scan reads new mail in the Inbox.

## Jira

To use the Jira channel, install Atlassian's Claude Code plugin before setup. By default a scan reads tickets assigned to you.

- **"make a task from PROJ-123"**: the agent summarises the ticket into a task and ties the task to it.
- **"update the ticket"**: the agent drafts a short summary from the task and posts it after you approve.
- **"update the task from its ticket"**: the agent tells you what changed that matters and updates the task after you approve.

Most tasks have no ticket, and a ticket can match a task of any size.

## Repos

A repo is a project folder where work gets done, with its own Beads store. Setup asks which to list. To add one later, ask the agent:

```
add the gateway repo at <path to its folder>, it holds the API gateway config
```

Say what the repo is for. The agent uses that description to suggest where work belongs.

To hand work to a repo, say where it belongs:

```
the queue change belongs in the billing repo
```

The agent creates a repo task in that repo's store and records a wait on it in the hub. The repo task says what must be true when the work is done. The work is planned in the repo, in a session you start there. The hub learns that the repo task is done from a scan, or from you.

## Add a channel

A new channel is a new file in `channels/`. Ask the agent to add it, or write a few sentences yourself. A system you can't reach directly still works when its news arrives through another channel:

```markdown
# ServiceNow

The ticket system other teams use. References look like
`servicenow:RITM0012345`.

## How to reach it

No direct access. Its updates arrive as notification emails, so
search the email channel for the ticket number.

## What's new

No separate search. Check notification emails for news on waits
that reference a ticket.
```

## Your notes

The last section of each channel file is yours, and an update never changes it. Use it for what is particular to you, such as mail rules that move messages, what to skip, and a different folder or ticket search for a scan to read.
