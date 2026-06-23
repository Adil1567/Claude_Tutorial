# claude_skills

A project for building, managing, and learning Claude Code skills.

## Skills

| Skill | Command | Description |
|-------|---------|-------------|
| `skill-builder` | `/skill-builder` | Build new skills, audit existing ones, or optimize skill quality following official best practices |
| `learn` | `/learn <topic>` | Generate an educational module for a topic: infographic overview, real-world examples, quiz, and practice tasks. Saves to `output/learn/<topic>.md` and posts to Notion. |

## Structure

```
.claude/
  skills/
    skill-builder/
      SKILL.md       # Skill instructions (discovery interview, build phase, audit checklist)
      reference.md   # Full technical reference (frontmatter fields, advanced patterns, troubleshooting)
```

## Conventions

- New skills go in `.claude/skills/<skill-name>/SKILL.md`
- Supporting files (docs, scripts) live alongside `SKILL.md` in the same directory
- Skill descriptions use the pattern: "Use when someone asks to [action], [action], or [action]."
- API keys go in environment variables — never hardcoded in skill files
- Keep `SKILL.md` under 500 lines; move detailed reference material to supporting files
