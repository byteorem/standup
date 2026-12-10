# Channels

A channel is the outside system. A connection is how the hub reaches it. A reference names the system and not the tool, so it stays true when the connection changes. A ticket keeps the same reference when lookup moves from notification emails to direct access.

## A channel is one markdown file

Adding a channel means adding a file. The plugin has no list of channels and no code for any of them, so a user can add a system the plugin has never heard of.

The agent opens a channel's file only when it deals with that channel. Channel details stay out of the guide, which loads in every session.

Setup records in each file the email tools and the Jira search it verified, and adds the repos the user chose. An update leaves the files alone, because they hold the user's setup and notes.

## There is no write setting

A write setting could disagree with what the connection can do. Permission to write comes from the user, each time, and not from a setting.

## Email

The plugin ships no email code. The [setup skill](../../skills/setup/SKILL.md) lists what the hub needs from the user's mail server.

- **A missing operation is added to the server.** A workaround in the hub would differ for every server.
- **"Recent" returns previews without bodies.** A scan reads many messages and opens few.
- **Every reference is built on the conversation ID.** Setup checks that the ID stays the same after a message moves to another folder. A reference that broke on a move would lose the wait's thread.

## Repos

All the repos are one channel, in one file. The agent uses each repo's description to route work without opening the repo.

A scan has nothing to search for on this channel. It checks only the repo tasks that the hub's waits reference.
