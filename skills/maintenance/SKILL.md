---
name: maintenance
description: Inspect or synchronize the installed agent skill links for Codex, Claude Code, and Pi.
---

# Maintain installed skills

Run [scripts/agents](scripts/agents) from this skill directory, or use
`~/.local/bin/agents` from a shell.

Start with `scripts/agents sync-skills --dry-run` to see which discovery
links would change. Give the user any conflicts the command reports.
Use `scripts/agents sync-skills` when the requested work authorizes
applying those changes. Skill contents stay in their installed framework
or personal configuration directories.
