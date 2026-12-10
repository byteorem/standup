# Glossary

Use these terms in Standup's docs and agent instructions, and not the words listed under "Avoid". [Data model](02_data-model.md) says how each one is stored.

**Hub**:
The one place that holds all of the user's **Tasks**, and where the user talks to the agent about them.
_Avoid_: Board, tracker, workspace

**Task**:
Something the user has taken responsibility for getting done, described by its outcome. It stays the user's even when someone else does the work.
_Avoid_: Issue, ticket, to-do, item

**Wait**:
Something outside the user's control that a **Task** is stuck on, such as a ticket, a person, or a reply.
_Avoid_: Blocker, hold, dependency

**Snooze**:
To hide a **Task** from the user's list until a date the user gives.
_Avoid_: Defer, postpone, park

**Suggestion**:
A change the agent proposes, such as a new **Task** or closing a **Wait**, which happens only if the user approves it.
_Avoid_: Proposal, candidate, recommendation

**Scan**:
A look through the **Channels** for anything the user should know: news on open **Waits**, and new things that aren't **Tasks** yet. It produces **Suggestions**.
_Avoid_: Sync, poll, triage, check, catch-up

**Channel**:
A place outside the **Hub** that it exchanges information with, in either direction, such as email, Jira, ServiceNow, or the user's **Repos**.
_Avoid_: Source, integration, service

**Connection**:
How the **Hub** reaches a **Channel**: directly, with a tool on the user's machine, or through another **Channel**.
_Avoid_: Channel type, connector, adapter, transport, means

**Repo**:
A project folder where work gets done, which keeps its own list of work. The **Hub** hands work to it and reads its progress, and never directs the work. All of the user's **Repos** together are one **Channel**.
_Avoid_: Project, workspace, codebase

**Repo task**:
A piece of work in a **Repo**'s own list, created by the **Hub** on behalf of a **Task**.
_Avoid_: Subtask, child task

**Reference**:
The name of one thing outside the **Hub** that a **Task** or **Wait** is tied to: something on a **Channel**, such as an email thread, a ticket, or a **Repo task**.
_Avoid_: Link, origin, pointer

**Guide**:
The file `STANDUP.md` in a **Hub**, which holds the hub's rules and guidance for the agent.
_Avoid_: Manual, instructions, prompt
