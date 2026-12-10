# Scan

The procedure is in the [`scan` skill](../../skills/setup/assets/skills/scan/SKILL.md). This page gives the reasons behind it.

## Two checkpoints

A scan avoids repeating itself with two separate checkpoints, one for each half.

- **News on waits: the last comment that records news.** When news doesn't end a wait, the scan suggests recording it as a comment with the time it arrived. The next scan counts only what came after, so no second ledger is kept. Other comments don't count, because the user may add one before reading a reply. If the user declines the comment, the same news can be reported again.
- **New requests: a time per channel.** Each channel has its own last scan time, so a channel that fails doesn't hold back the others.

## The scan timer

[`scan_timer.py`](../../skills/setup/assets/scripts/scan_timer.py) keeps the time per channel, so the agent never types a timestamp. A time typed by the agent could be wrong in a way nobody notices.

```mermaid
sequenceDiagram
    participant A as Agent
    participant T as scan_timer.py
    participant C as Channel

    A->>T: begin email
    Note over T: notes the time now in scan-started.json
    T-->>A: since, the last scan time
    A->>C: read what arrived since then
    alt the read covered everything since the last scan
        A->>T: done email
        Note over T: saves the noted time to last-scan.json
    else reading failed partway
        Note over A,T: done never runs, so last-scan.json keeps the old time
    end
```

- **The saved time is when the scan started.** Anything that arrives during a scan is picked up by the next one.
- **The time is saved only after a complete read.** A channel that fails partway keeps its old time, and the next scan covers what this one missed. A scan over a range the user named saves a time only if it leaves no gap.
- **One scan runs at a time in a hub.** Two at once would overwrite each other's noted start time.

## Judgment in place of numbers

- **A quiet wait has no time limit.** How long is too long depends on what the wait is for, so a fixed number would be wrong for most waits. A user who disagrees with the agent's judgment adds a convention.
- **Only a clear request becomes a suggestion.** A scan that reports every maybe gets ignored.
