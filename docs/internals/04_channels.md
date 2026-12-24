# Channels

A reference names the outside system, so changing how the hub reaches it preserves the history of the wait. A ticket first read through email can later be read directly.

The [add-channel skill](../../skills/add-channel/SKILL.md) uses one [template](../../skills/add-channel/assets/channel.md) during setup and later. Each `channels/<name>.md` holds the connection, its [access list](03_scan.md#the-access-list) and the user's conventions. Keeping these in the hub avoids shipping vendor assumptions and loading unrelated channel details in every session.

An existing tool costs the least to maintain. Notifications can cover a system without direct access, in which case `via` names the channel that is read. A local script makes sense when access is otherwise missing or payloads swamp the reader.

Stable IDs keep references useful across moves. Sender identity distinguishes replies from reminders. A successful lookup alone cannot establish search coverage, so pagination and range checks are separate.

## Tickets

A tracker is one source of work among several, and the only one where being assigned something settles whose it is. `creates_tasks` marks such a channel. Tickets and tasks are not synced: the hub holds private detail, and a ticket's readers need a summary.

## Nothing goes out

Standup writes to no channel. Scans cannot, and skills only show text. A user who wants something posted asks for it, and the tool they use asks for its own permission.

## Repos

`channels/repos.md` lists the repos. Their purpose tells the lead what the user works on, and their paths tell `work` where to start an agent. The table is the only registry.
