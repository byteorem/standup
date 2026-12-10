# Architecture

Standup is one Claude Code plugin whose `setup` skill creates a hub. After setup, the user opens Claude Code in the hub's folder and talks to the agent. The plugin plays no further part.

```mermaid
flowchart TB
    user(["User"])
    subgraph hub["Hub folder"]
        guide["CLAUDE.md and STANDUP.md<br/>conventions and the guide"]
        agent["Agent<br/>Claude Code, opened in the hub"]
        store[(".beads/<br/>task store")]
        scan["scan skill<br/>and scan timer"]
        state[".standup/<br/>last scan times"]
        channels["channels/*.md<br/>one file per channel"]
    end
    outside(["Email, Jira, repos"])

    user <-- "asks, approves" --> agent
    guide -- "loaded in every session" --> agent
    agent -- "runs bd" --> store
    agent -- "runs when asked for updates" --> scan
    scan -- "writes" --> state
    agent -- "reads before reaching a channel" --> channels
    channels -- "name the connection to" --> outside
```

## A hub runs its own copies

Setup copies the guide, the `scan` skill, and the scan timer into the hub. A hub runs its own copies so that it keeps working when the plugin is updated, disabled, or uninstalled. The `scan` skill sits under `skills/setup/assets/` for the same reason: in the plugin's own `skills/` folder it would become `/standup:scan`, available in every folder.

Running setup again replaces the shipped files whole, so there is nothing to merge. It leaves `CLAUDE.md` and the channel files alone.

## Everything personal lives in the hub

- Nothing goes in the plugin's data folder, because Claude Code deletes it when the plugin is uninstalled.
- There is no settings file. Only the agent reads the channel files, and an agent reads plain words better than keys.
- State that must be exact is JSON in `.standup/`, written by a script and never by the agent.
- Setup adds no git remote and no Dolt remote, and turns automatic backup off, because tasks hold details of the user's work that were never meant to leave the machine.

## One guide, one skill, one script

The hub is used for nothing but tasks, so nearly all its guidance is in one guide that loads in every session. Splitting it into skills would hide guidance until a skill happened to load.

The scan gets a skill because its steps must run in order. Its timer is a script so that the agent never types a time.

The guide and the skill say only what the agent couldn't know or wouldn't do by itself. A line that tells the agent what it already does well narrows its judgment for no gain. That is why the guide gives no format for the task list.

Beads writes its own guidance into the hub's `CLAUDE.md`, written for a code project: it describes commits and pushes, and filing beads for follow-up work. The guide says that it wins where the two disagree. Setup keeps the Beads text below its own, so `bd` usage stays available to the agent.

The hub hands a repo the outcome and the context. The repo decides how to get the work done.

## Setup can stop partway

Setup writes a channel's file even when the channel fails its check, and lists the failures at the end. A hub with one broken channel is still useful, and the user can fix the channel without starting over.

Setup writes the guide after everything else, in a new hub and in a migration alike. A store with a guide beside it selects the update path. Without the guide, setup checks what is already done before it resumes. It keeps no record of which step it reached.

## Moving an existing store over

A folder that already has a Beads store holds tasks the user cares about, in a shape setup has never seen.

- **The user approves every change, a chunk at a time.** The agent's reading of an unfamiliar store can be wrong. A chunk is one piece of work, which keeps each change beside its context.
- **Only open tasks are rewritten, and the ID prefix is kept.** Closed tasks still answer questions about past work, and other places may mention the old IDs.
- **A replaced skill or script is deleted.** Left in `.claude/skills/`, it keeps loading and can contradict the guide.
- **The backup is offered before the first change.** Deleted files and rewritten tasks have no other way back. The user may decline.
- **A remote is removed only if the user agrees.** The user may have a reason to keep it that setup can't see.

## Out of scope

Standup leaves these out on purpose: scheduled or automatic runs, built-in routines such as an end-of-day review, recurring reminders, chat systems such as Slack, and reaching the hub from another folder.
