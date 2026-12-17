# Scan

The [scan skill](../../skills/scan/SKILL.md) owns the conversation. [scan.py](../../scripts/scan.py) uses the Claude Agent SDK to read channels concurrently. One query per reading channel keeps pagination and message bodies out of the main conversation. A channel with “No separate search” that names one other channel shares that channel's read. Repo references go to the repos channel. Scans default to Haiku to keep reading cheap, and a model convention can raise a channel to Sonnet when needed.

## Two checkpoints

A channel's last complete search tells us where to start looking for **new requests**. It says nothing about what the user acknowledged. A wait's own **news** starts at creation or the arrival time recorded in the last approved news comment. Using comment creation time would skip intervening events. Declined news can appear again. An owed reply needs only the thread since task creation.

[standup.py](../../scripts/standup.py) records the start of a read in `.standup/scan-started.json`. Saving that start in `last-scan.json` after full coverage leaves arrivals during the read for next time. A partial read, skipped search or narrower range leaves the old checkpoint intact. The first chosen range establishes the initial baseline. Asking for that range before any query avoids paying twice for other reads.

The scanner serializes checkpoint changes around the concurrent queries because channels share files. Unique temporary files and atomic replacement prevent torn writes. They don't merge competing scans, so a hub runs one scan at a time. Six hours bounds the life of an abandoned start. UTC timestamps keep comparisons independent of local clock changes and older offsets still parse.

## Read-only access

Queries load project and user settings in the hub to find its MCP connections. The SDK's `can_use_tool` callback and a `PreToolUse` hook enforce the same read-only policy, including calls already permitted by local settings. They block delegation, file edits, shell composition and mutating tools. Only recognized read commands and read-shaped MCP names pass. A tool's implementation still has to honor its name. Unsupported CLIs and custom scripts can leave gaps.

## Judgment and coverage

The scanner validates structured results and checks each assigned reference and search against reported coverage. An ambiguous outcome can follow a complete read. A missing page can hide other requests, so it prevents a checkpoint. One channel's failure leaves other results usable.

An expected date replaces judgment about quiet waits. Otherwise the reason for waiting and recent activity matter more than a fixed cutoff. Even a wait without a reference can go quiet. Drafts need an existing destination and history. They stay in the conversation so the user can review the audience and wording before asking to send.
