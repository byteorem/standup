# /// script
# requires-python = ">=3.9"
# ///
"""Keep the time each channel was last scanned, so a scan reads only what is new.

    uv run --script scripts/scan_timer.py begin <channel>
    uv run --script scripts/scan_timer.py done <channel>
    uv run --script scripts/scan_timer.py show

begin  prints the channel's last scan time as JSON ("since" is null if it
       was never scanned) and notes the time now.
done   saves the time noted by begin as the channel's last scan time. Run it
       only after the channel was read to the end. Skipping it is safe: the
       next scan then starts from the old time again.
show   prints every saved time.

Times are saved in .standup/last-scan.json in the hub folder, which is the
folder above this script's own.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

STATE = Path(__file__).resolve().parent.parent / ".standup"
SAVED = STATE / "last-scan.json"
NOTED = STATE / "scan-started.json"


def read(path):
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        sys.exit(f"{path} is not valid JSON ({err}). Fix or delete it, then run again.")
    if not isinstance(data, dict):
        sys.exit(f"{path} should hold a JSON object. Fix or delete it, then run again.")
    return data


def write(path, data):
    STATE.mkdir(exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def usage(problem):
    sys.exit(f"{problem}\n\nUsage:\n  scan_timer.py begin <channel>\n  scan_timer.py done <channel>\n  scan_timer.py show")


def main(argv):
    if len(argv) == 1 and argv[0] == "show":
        print(json.dumps(read(SAVED), indent=2, sort_keys=True))
        return
    if len(argv) != 2 or argv[0] not in ("begin", "done"):
        usage("Expected begin <channel>, done <channel>, or show.")
    action, channel = argv
    if not channel.replace("-", "").replace("_", "").isalnum():
        usage(f"'{channel}' is not a channel name. Use the channel file's name without .md, such as email.")

    noted = read(NOTED)
    if action == "begin":
        started = datetime.now().astimezone().isoformat(timespec="seconds")
        noted[channel] = started
        write(NOTED, noted)
        print(json.dumps({"channel": channel, "since": read(SAVED).get(channel), "started": started}))
        return

    if channel not in noted:
        sys.exit(f"No scan of '{channel}' was begun. Run 'begin {channel}' before reading the channel, then 'done {channel}' after.")
    saved = read(SAVED)
    saved[channel] = noted.pop(channel)
    write(SAVED, saved)
    write(NOTED, noted)
    print(json.dumps({"channel": channel, "saved": saved[channel]}))


if __name__ == "__main__":
    main(sys.argv[1:])
