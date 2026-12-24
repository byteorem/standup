# Glossary

Use these terms in the guide, skills and docs. See the [data model](02_data-model.md) for storage.

- **Hub.** Where the user manages everything they have taken responsibility for.
- **Task.** An outcome the user owns, even if somebody else does the work.
- **Subtask.** A task that forms part of another task. A project is a top-level task with subtasks.
- **Wait.** Something outside the user's control holding up one or more tasks.
- **Owed reply.** A task to answer someone waiting on the user.
- **Watched task.** Something a coworker probably has, which the user wants to know about if nobody answers.
- **Backlog item.** Something worth doing later that nobody asked for.
- **Defer.** Hide a task until a date the user gives.
- **Entry.** One dated comment on a task. Its opening words say what kind it is.
- **State.** The entry that says where a task stands. The latest one is shown.
- **Overview.** Everything open, sorted by what needs the user first.
- **Channel.** An outside system the hub reads.
- **Access list.** The tools, commands and folders a scan may use for one channel.
- **Scan.** A requested read of the channels for news and new requests.
- **Reader.** The model query that reads one channel and reports facts.
- **Lead.** The model query that decides what each finding has to do with the user's work.
- **Finding.** One thing a scan found, kept until the user settles it.
- **Exact match.** A finding whose thread or ticket is already on a task or wait. Anything else the lead matches is a guess.
- **Repo.** A project folder where work is done.
- **Agent.** A Claude Code session in a repo, linked to one task.
- **Report.** An entry an agent adds to its task when it is ready for review, stuck or done.
- **Reference.** The name and ID of one outside thread or ticket.
- **Guide.** The plugin's `STANDUP.md`, loaded in every hub session.
