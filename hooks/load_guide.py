# /// script
# requires-python = ">=3.9"
# ///
"""Load the guide into a session that starts in a hub.

Claude Code runs this when a session or a subagent starts, and adds the text
it returns to the context. Outside a hub it returns nothing.

A hub is a folder with a .beads/ store and the marker .standup/hub.json, which
setup writes last. A folder with a store and its own STANDUP.md is a hub from
before the guide moved into the plugin. It still loads that copy by itself, so
it gets a note to run setup and no second guide.

It also refreshes the hub's copy of agent.py, which repo sessions run by a path
that must survive plugin updates.
"""
import json
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "standup.py"
GUIDE = ROOT / "skills" / "setup" / "assets" / "STANDUP.md"
AGENT = ROOT / "scripts" / "agent.py"
LAYOUT = 3
BEFORE_3 = (
    "\n\n## Finish the update\n\nThis hub was made by Standup 2. Tell the user once, and offer to run "
    "/standup:setup, which gives each channel an access list and offers to move repo beads into the hub. "
    "Until then a scan skips channels without an access list."
)
OLDER_HUB = (
    "This Standup hub was set up by an older version of the plugin. "
    "Tell the user to run /standup:setup here to update it."
)


def layout(marker):
    try:
        return int(json.loads(marker.read_text(encoding="utf-8")).get("layout", 1))
    except (ValueError, TypeError, AttributeError):
        return 1


def main():
    if os.environ.get("STANDUP_SCAN"):
        return  # A scan's own queries have their own instructions.
    try:
        event = json.load(sys.stdin)
    except ValueError:
        event = {}
    hub = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or Path.cwd())
    if not (hub / ".beads").is_dir():
        return
    if (hub / ".standup" / "hub.json").is_file():
        text = GUIDE.read_text(encoding="utf-8")
        text = text.replace("{{TODAY}}", date.today().isoformat())
        text = text.replace("{{SCRIPT}}", f'"{SCRIPT.resolve().as_posix()}"')
        if layout(hub / ".standup" / "hub.json") < LAYOUT:
            text += BEFORE_3
        copy = hub / ".standup" / "agent.py"
        try:
            if not copy.exists() or copy.read_bytes() != AGENT.read_bytes():
                copy.write_bytes(AGENT.read_bytes())
        except OSError:
            pass  # The guide matters more than a fresh copy.
    elif (hub / "STANDUP.md").is_file():
        text = OLDER_HUB
    else:
        return
    sys.stdout.reconfigure(encoding="utf-8")
    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": event.get("hook_event_name", "SessionStart"),
                "additionalContext": text,
            }
        },
        sys.stdout,
    )


if __name__ == "__main__":
    main()
