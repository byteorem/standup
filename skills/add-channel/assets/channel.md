---
# What a scan may use to read this channel. It refuses everything else.
tools: []          # exact MCP tool names, such as mcp__outlook__search_mail
commands: []       # exact commands, with * for the parts that change, such as "gh pr list *"
folders: []        # folders in the hub it may read, also for saved attachments
refuse: {}         # inputs never to send to those tools, such as {folder: Private}
creates_tasks: false   # true for a tracker where a ticket assigned to you is your work
---
# <Channel name>

<What this channel is.> References look like `<name>:<ID>`.

## How to reach it

<Connection, tools or commands, and how to recognize the user's own messages. Any unverified checks.>

## Checking a reference

<How to look up one thread or ticket in full, and tell what changed and when.>

## Attachments

<How to see which files came with a message, and how to open or save one. Or that there is no way.>

## What's new

<Search scope, time bounds, pagination and how to tell coverage is complete.>

## Conventions

<!-- Your rules for this channel, such as folders or projects to include,
     automated notices to ignore, or how to address people. -->
