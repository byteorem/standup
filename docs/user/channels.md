# Channels

Run `/standup:add-channel` in the hub to connect something or check it again. Name a real thread, ticket or task the agent can try reading. Say what should count in a scan. If access fails, the agent tells you what remains unverified. Fix access and run the same command again.

The agent tries a tool you already have, then notifications through another channel. If neither works well, it can help you set up a small local script. Reading is fine. Writing to a channel requires your request.

## Four examples

### Outlook

> Use my Outlook connection. Try the gateway renewal thread. Include Inbox and Tickets, ignore digests, and check Sent for my replies.

The agent checks that the conversation can still be found after a move and that it can recognize your own messages. Your reminder to the cert team won't count as news from them.

### Jira

> Use the Atlassian plugin. Try PROJ-123 and scan changes assigned to me in PROJ and OPS.

Ask “make a task from PROJ-123.” Further changes on that ticket count toward the same task. “Draft a status update for PROJ-123” gives you a draft. Ask to post it when ready.

### GitHub

> Use gh for the billing repo. Try pull request 42 and look for new review requests for me.

The agent checks that it can distinguish that pull request from number 42 in another repo and read every page of requests. A new review request can become an owed reply or a review task, depending on what was asked.

### ServiceNow through email

> Our ServiceNow notices go to Tickets. Look up RITM0012345 there. No separate search.

The agent looks for that number in email when checking the wait. A matching approval can end the wait. A notification about an unrelated ticket doesn't create a task.

## Repos

Setup offers repos next to your hub. You can also say “add the gateway repo at ../gateway, it holds the API gateway config.” The description helps the agent suggest where work belongs.

Ask “what are my agents working on?” or run `/standup:repo` for a snapshot across connected repos. “Where are we with gateway?” or `/standup:repo gateway` shows more of its recent commits, worktrees, Claude Code sessions and repo tasks where available. Re-check older connections with `/standup:add-channel` if a repo is missing.

Ask “how does auth work in gateway?” and the agent reads the relevant code. These questions leave files and tasks alone. Session logs stay private unless you ask for details about a specific background session.

If repeated read prompts get in the way, you can add individual repo paths to `permissions.additionalDirectories` in the hub's `.claude/settings.local.json`. Choose carefully. [Claude Code permissions](https://code.claude.com/docs/en/permissions) also extend automatic edit approval to those folders in `acceptEdits` mode.

Ask “hand the queue change to billing.” In a Beads repo the agent creates a repo task and records a wait in the hub. Start a session in that repo to plan and do the work. Scans flag a repo task becoming blocked or closed. Without Beads, use an existing channel such as GitHub or track a plain wait.

## Your notes

Tell the agent your conventions for a channel, such as which folders to include, bots to ignore or tone to use. Re-checking the connection keeps those preferences.
