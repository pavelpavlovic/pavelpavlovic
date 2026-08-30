# Skills

Skills installed in this repository. Claude Code picks them up automatically
when a session runs with this repository as the working directory.

## grill-me / grilling

Source: [mattpocock/skills](https://github.com/mattpocock/skills)
(`skills/productivity/grill-me`, `skills/productivity/grilling`), commit `6654f6b`.
Licensed MIT — see `LICENSE-mattpocock-skills.txt`.

Copied verbatim, no local modifications.

- **grill-me** — user-invoked only (`/grill-me`). A stub that hands off to `grilling`.
- **grilling** — the actual method: a relentless round-based interview that maps a
  plan as a design tree and walks its frontier until nothing is silently assumed.
  Also model-invocable, so asking to "stress-test" or "grill" an idea reaches it too.

`grill-me` depends on `grilling`; keep both.

To update, re-copy both directories from upstream and refresh the commit hash above.
