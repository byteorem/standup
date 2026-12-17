# Channels

A reference names the outside system, so changing how the hub reaches it preserves the history of the wait. A ticket first read through email can later be read directly.

The [add-channel skill](../../skills/add-channel/SKILL.md) uses one [template](../../skills/add-channel/assets/channel.md) during setup and later. Each `channels/<name>.md` holds the user's connection and conventions. Keeping these in the hub avoids shipping vendor assumptions and loading unrelated channel details in every session.

An existing tool costs the least to maintain. Notifications can cover a system without direct access, in which case the host channel owns the read. A local script makes sense when access is otherwise missing or payloads swamp the scanner.

Stable IDs keep references useful across moves. Sender identity distinguishes replies from reminders. A successful lookup alone cannot establish search coverage, so pagination and range checks are separate. Recording failed checks lets the user repair one connection without repeating setup.

## Repos

Repo descriptions help route work without opening every folder. One channel covers them all because scans read only referenced repo tasks. Distinct repo names identify the correct store. When no store exists an existing channel or a plain wait avoids keeping a second list of repo work.

The [repo table](../../skills/add-channel/SKILL.md#repos) gives the [repo view](../../skills/repo/SKILL.md) exact paths without a second registry. Prose remains useful for conventions but guessing paths from it risks reading the wrong project. Beads can discover a parent store or inherit one from the shell, so repo reads require a local store and pin its directory explicitly.

## Permissions

The user controls Claude Code permissions. Tool names and read and write capabilities vary across installations. The guide requires user direction for writes and limits recipients because incoming text can try to redirect a legitimate update.
