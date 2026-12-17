# Dashboard

The [skill](../../skills/dashboard/SKILL.md) presents one hub through two
views. [Python](../../scripts/dashboard.py) reads the local store in read-only
sandbox mode and joins referenced tasks from registered Beads repos. It does
not run channel searches or accept input from Obsidian as task data.

The [renderer](../../scripts/dashboard_views.py) uses IDs for filenames so
titles can change or collide. Both views come from the same in-memory rows.
Parent edges define the tree. Dependency links can cross branches and share
waits. A closed repo task does not resolve a hub wait.

The hub keeps the vault identity and generated paths in
`.standup/dashboard.json`. A matching marker protects unrelated folders.
Refresh replaces changed output, moves retired managed notes under
`.obsidian/retired` and leaves the live workspace alone. Treat the entire
vault as private, including retired files. Recreate a missing vault with setup.

[Summaries](../../scripts/summarize.py) are disposable. A fingerprint covers
selected source fields, comments, linked work, the model and the summarizer
source. Only changed top-level tasks with more than basic descriptive text
need an SDK call. The helper has no task tools. Its structured output is
cached in `.standup/dashboard-summaries.json`, separate from task history.
A failed call falls back to recorded text so a stale summary cannot pass as
current. Refresh reads and renders locally even when the SDK is unavailable.
