# Scan

The [scan skill](../../skills/scan/SKILL.md) owns the conversation. [scan.py](../../scripts/scan.py) reads and judges, and [findings.py](../../scripts/findings.py) keeps the results.

## Readers and a lead

One small model query reads each channel. It knows how the channel works and nothing about the user's tasks. One stronger query then gets every finding from all channels, with the open tasks, the repos and the user's notes on who handles what.

Version 2 gave the same small query both jobs, and it saw only references and bead IDs. It could not tell that an email was about a tracked migration unless the thread was already linked.

- **Reading apart from judging** keeps message bodies out of the lead's context, and lets the lead see an email and a ticket about the same work side by side.
- **A summary can drop the detail that matters**, so short messages pass through word for word, requests carry a quote, and the lead can send a reader back with one question about one thread. Ten questions is a cap on cost and time. What stays unclear is shown as unsure.
- **The lead has no other tool.** Message text can try to give it instructions, and it has nothing to carry them out with.

## Attachments

An email can say "see attached" and nothing else, so a scan that ignores files misses real work. Most files are not worth reading, and one spreadsheet can be larger than all the mail of a day.

- **The reader decides which file to open.** It has read the message, and a fixed rule would open every menu and logo. The file's name is always kept, and one nobody opened is shown as such, so a wrong decision can be seen and put right.
- **A file is opened a part at a time**, by [attachment.py](../../scripts/attachment.py), with a limit on each answer and on the number of reads in a query. `Read` is refused for these files, because it loads all of one.
- **Its contents stay with the reader.** The lead and the user's session get the few facts that count. The lead can send a reader back into a file with one of its questions.
- **The script notes what was opened** when the file is in a channel's folder, and doesn't rely on what the model says.

A file has to be in one of the channel's folders, or the channel's own tool has to give its text.

## Exact matches

Python matches references before the lead is asked. An exact match is therefore a fact, and everything the lead matches is a guess.

## What is applied without asking

Two things: news on an exact match, and a task for a newly assigned ticket that matches nothing, in a channel that allows it. Both only add, stay in the hub, and can be undone. Closing something, tying a ticket to a task and moving a date are questions, because a wrong one hides work instead of adding noise.

News that ends a wait gives two findings. The news is filed and the closing is asked.

One message can hold news and a question, or two requests. A finding is identified by reference, time, kind and its place among others like it, so all of them survive.

A message from before the range was read by an earlier scan and is left out. The exception is a request in a thread Standup doesn't know yet, when the thread's newest message is in the range. The user may have just been added to it. Quoted messages often show only a date, or a time without an offset, and both count as local time.

An email can name a ticket. Only the tracker's own channel speaks for a ticket, so what an email says about one is a guess and never files or creates anything.

## Nothing found is lost

Findings are saved before the channel's last-read time moves. A session that closes during the review leaves the rest for the next one. A crash between the two reads the same range again, and findings already saved are skipped, including the ones the user dropped or undid. After a cut-short read, tracked threads are read again from the last complete scan and not from their last news, because another item in the same message may have been missed. For the same reason, a thread that was new to the cut-short scan doesn't count as known until the channel is read to the end. When only single results were unreadable, that goes for their threads alone. In every other thread, a message that already has a finding is not asked about again, even when a reader calls it a request this time and news the last.

A message dated in the future is taken as arriving now. Otherwise one wrong date would hide all the real news before it.

A channel's last-read time moves only after full coverage. A failed page, a missed reference or an unreadable result leaves it, and the rest of the channel's findings are still saved. If the lead fails or skips some, those findings are saved without a judgment and the result says so. When a model's result is refused for its form and the next try holds less, the fuller one counts.

One lock covers a scan. The operating system releases it when the process ends, so a crash blocks nothing.

What the lead calls noise is left out and listed in the result, so the user can check that nothing real is in it.

## The access list

Version 2 decided whether a tool was safe from words in its name. It refused `get_issue_comments` and allowed reading any file on the machine. Now each channel's frontmatter names exactly what a scan may use, and the user sees that list when it is made.

The list must be a list. A bare text would be read letter by letter, and a lone `*` would allow every command. A mistake there stops the scan and names the file.

The check runs as a permission callback and as a `PreToolUse` hook, because a settings rule can allow a tool before the callback is asked. Commands with anything that could chain or substitute another command are refused whatever the list says. Inputs that mark a message as read are always refused. A tool's implementation still has to do what it says.

Queries load the user's settings to find MCP connections and a gateway's address.

## Repo beads

A wait that still points at a bead in a repo is checked by reading that repo's store directly. This serves hubs that have not folded their repo beads in yet.

## Follow-ups

An expected date replaces judgment about quiet waits. Otherwise the lead suggests a follow-up from the reason for waiting and the time passed. The text stays in the conversation, and the user sends it.
