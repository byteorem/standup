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
"""
import json
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "standup.py"
GUIDE = ROOT / "skills" / "setup" / "assets" / "STANDUP.md"
OLDER_HUB = (
    "This Standup hub was set up by an older version of the plugin. "
    "Tell the user to run /standup:setup here to update it."
)


def main():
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
