---
name: scan
description: Use when the user asks for updates, replies, what's new, or to be caught up. Checks the hub's waits and looks for new requests on its channels, then suggests changes.
---

# Scan

Change no task and no channel during a scan. If the user asks for one half, such as "did anyone get back to me?", run only that half.

## News on waits

Go through every open wait: `bd list --label wait --status blocked --limit 0`. A wait's reference names its channel, or a repo listed in `channels/repos.md`.

- A wait has news when something happened on what it references after the wait was created and after the last comment that records news (`bd comments <wait>`). For an email wait that is a newer message on its thread. For a repo task it is a change of status.
- Skip a wait you have no way to look up, such as one on a person, without mentioning it.
- When the news ends the wait, suggest closing it with the outcome as the reason. If it leaves the task unresolved, such as a rejected request, suggest the next step too.
- When the news doesn't end it, such as "we're looking into it", suggest recording it on the wait with `bd comment`, with the time the news arrived. The next scan reports only what came after. Other comments don't count as news seen.
- When a wait has had no news and no comment for a long time, given what it is for, suggest following up. Record the user's answer as a comment, so the nudge isn't repeated until the wait goes quiet again.

## New things

For each channel whose file says how to find what's new:

1. Run `uv run --script scripts/scan_timer.py begin <channel>`. It prints `since`, the time of the last scan. When `since` is null, ask the user how far back to go. When the user names a range, use theirs.
2. Read everything that arrived since then. Where the channel returns pages, read every page back to that time.
3. Run `uv run --script scripts/scan_timer.py done <channel>`, only after a complete read from `since` up to the start of this scan. On the first scan, the start the user chose stands in for `since`. If reading failed partway, or the user's range leaves a gap at either end, leave it out, and the next scan covers the gap.

What to suggest:

- Suggest a task only for a clear request to the user, and say which bigger piece of work it belongs in when that is plain. Leave out mail that might or might not need them, without mentioning it.
- Something new on a thread or ticket that a task or wait already references is news for that bead, never a new task. Suggest the change it calls for, and stay quiet when it calls for none.
- A bare notification, such as "Your request RITM0012345 was approved", matters only when a wait has that number.
- For email, read the previews first and open only the messages that look like a request or belong to a referenced thread.

## Ending

Send one numbered list of what would change, with anything found by both halves listed once. Apply nothing until the user replies. They settle the list in one reply, such as "yes except the second".
