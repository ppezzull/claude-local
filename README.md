# claude-local

One Claude Code launcher, one file per profile. `claude-local` with no name
starts the crafthost profile. `claude-mac` is `claude-local mac`.

```bash
claude-local --list
claude-local --check mac
claude-local mac
```

A profile is a shell file in `profiles/`. Copy `profiles/mac` and change the
models. `claude-local <name>` picks it up. Nothing else to register.

| Field | Meaning |
|---|---|
| `CFG_NAME` | Config dir `~/.claude-<name>`. Transcripts stay per profile. |
| `SESSION` | tmux prefix, `a-mac` or `a-local`. |
| `BASE_URL` | Anthropic-compatible endpoint. |
| `AUTH` | `ollama`, or `keychain:<service>`. The token is never in the file. |
| `OPUS` `SONNET` `HAIKU` | Model ids for the three Claude slots. |
| `ALIASES` | Optional Ollama aliases: `name\|base\|num_ctx`, space-separated. |
| `LIGHT` | Comma-separated tools to drop. The crafthost 14B models need this. |
| `SIMPLE` | `1` sets the short system prompt. Same reason. |
| `CLEAR_API_KEY` | `1` for a local Ollama endpoint, so the main profile's key does not win. |

Installed copies are symlinks to `bin/`. Edit a profile here and the next
launch uses it.
