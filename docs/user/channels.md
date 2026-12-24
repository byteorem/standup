# Channels

Run `/standup:add-channel` in the hub to connect something or check it again. Name a real thread or ticket the agent can try reading. Say what should count in a scan. If access fails, the agent tells you what remains unverified. Fix access and run the same command again.

The agent tries a tool you already have, then notifications through another channel. If neither works well, it can help you set up a small local script.

## What a scan may use

Each channel has a list of the tools, commands and folders a scan may use. The agent proposes it and shows it to you. A scan refuses everything else, so leave out anything that can write. The list is at the top of the channel's file in `channels/`, and you can edit it.

## Attachments

A scan notes which files came with a message. It opens an Excel, PDF or text file only when the message points at something in it that matters to you, such as "your part is on the second sheet", and it keeps the few facts that count. If it left one closed, it says so, and you can ask it to look inside.

Your mail connection needs a way to save a file into the hub or to give its text. The agent checks that when you add the channel.

## Four examples

### Outlook

> Use my Outlook connection. Try the gateway renewal thread. Include Inbox and Tickets, ignore digests, and check Sent for my replies.

The agent checks that the conversation can still be found after a move and that it can recognize your own messages. Your reminder to the cert team won't count as news from them.

### Jira

> Use the Atlassian plugin. Try PROJ-123 and scan changes assigned to me in PROJ and OPS.

Ask “make a task from PROJ-123.” Further changes on that ticket count toward the same task. “Draft an update for PROJ-123” gives you the text. Tickets newly assigned to you become tasks without asking, if you want that for this channel.

### GitHub

> Use gh for the billing repo. Try pull request 42 and look for new review requests for me.

The agent checks that it can distinguish that pull request from number 42 in another repo and read every page of requests. A new review request is something the scan asks you about.

### ServiceNow through email

> Our ServiceNow notices go to Tickets. Look up RITM0012345 there. No separate search.

The agent looks for that number in email when checking the wait. A matching approval can end the wait. A notification about an unrelated ticket doesn't create a task.

## Repos

Setup offers repos next to your hub. You can also say "add the gateway repo at ../gateway, it holds the API gateway config." The description helps a scan tell what is yours, so name the systems people mention when they write to you about it.

[Hand work to agents](agents.md) covers starting work in a repo.

## Your notes

Tell the agent your conventions for a channel, such as which folders to include, bots to ignore or tone to use. Re-checking the connection keeps those preferences.
