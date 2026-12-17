# Architecture

The plugin owns shared behavior. The hub owns personal information. Updating the plugin replaces the [guide](../../skills/setup/assets/STANDUP.md), skills and scanner together. Removing it leaves tasks and conventions intact. The first line of the hub's `CLAUDE.md` asks the agent to stop changing tasks if the guide is missing.

## Session context

[The hook](../../hooks/load_guide.py) supplies the guide at session start, resume, compaction and subagent start. The hook inserts today's local date and a quoted script path because injected text cannot rely on plugin variable expansion.

Project installation keeps the skills out of unrelated code projects. The hook recognizes a finished hub by its Beads store and `.standup/hub.json`. A store with a local guide and no marker gets an upgrade notice to prevent conflicting guides.

## Dividing the work

Every session needs the task rules. Separate skills handle [status](../../skills/status/SKILL.md) (overview and single-task drill-down) and the ordered workflows of [setup](../../skills/setup/SKILL.md), [connecting a channel](../../skills/add-channel/SKILL.md), [scanning](../../skills/scan/SKILL.md) and [tidying](../../skills/tidy/SKILL.md). Plain language conventions let the user change presentation and judgment while the guide's rules protect approval and privacy. Claude Code permissions stay under user control.

[standup.py](../../scripts/standup.py) joins Beads views for both hub status and single-task trees, runs read-only structural hygiene checks and keeps exact scan times. It uses the explicit hub path, Claude Code's project directory or the working directory in that order, so a shell can change folders without changing hubs. Beads handles all task writes directly. The agent interprets findings and decides what to suggest.

[scan.py](../../scripts/scan.py) shares that hub resolution and uses the same status and checkpoint functions. Keeping the Claude Agent SDK dependency in this script lets `uv` install it only for scans. Python handles routing, [read-only tool checks](03_scan.md#read-only-access) and coverage while each channel query interprets its own history and prepares drafts for review.

The [repo skill](../../skills/repo/SKILL.md) keeps outside activity separate from daily hub status. One Claude Code session list gives all repos the same snapshot. Git supplies linked worktree paths so a session started in a different checkout still counts. Independent reads with timeouts keep partial results useful when one tool fails.

## Setup and migration

The hub keeps channels and conventions locally because plugin data can disappear on uninstall. Tasks can contain private details. A fresh hub has no remote and automatic backup is disabled. Beads' code project guidance would encourage pushes and unsolicited tasks, so setup skips agent instructions and supplies a short `.beads/PRIME.md` for any Beads hook.

The marker is written last. An interrupted setup can resume by inspecting existing files. An inaccessible channel can be repaired later without blocking use of the hub.

[Migration](../../skills/setup/references/migration.md) keeps IDs and closed history. Chunked approvals let the user catch a mistaken interpretation before it spreads. A backup can recover changed tasks, while a Git commit can recover replaced skills. Remotes may serve a purpose the agent cannot infer, so removal needs approval.

Standup 0.1 copied its guide, scan skill and timer into each hub. Setup retires those copies so they cannot override newer behavior.
