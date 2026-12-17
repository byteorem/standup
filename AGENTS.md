# Standup

Standup is a Claude Code plugin for a personal task hub backed by Beads. `skills/setup/` creates the hub from the files under `skills/setup/assets/`. `assets/STANDUP.md` is the guide, which `hooks/load_guide.py` loads into every hub session. `skills/scan/` is the scan.

Use the terms in [docs/internals/00_glossary.md](docs/internals/00_glossary.md) when you name something in the guide, a skill, the README, or the docs.

## Changing the hub's behavior

- Read the [internals docs](docs/README.md#working-on-standup) first.
- Keep the guide and the `scan` skill short. Add a line only where an agent in a real hub got something wrong without it.
- Try a change in a throwaway hub before committing it: run `/standup:setup` in an empty folder with `claude --plugin-dir <this repo>`.
- Before proposing a `bd` command, run it in a throwaway Beads store.

## Documentation

- `docs/user/` helps a person use a hub: what to say to the agent and what happens. Leave out how anything is stored or built.
- `docs/internals/` holds the decisions behind the plugin and the reason for each. Link to the guide or a skill, and don't repeat what it tells the agent.
- When a change makes a page wrong, rewrite or remove the affected text in the same change.
- Tracked files describe the plugin for anyone. An example names a system only as an example.
