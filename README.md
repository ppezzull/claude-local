# claude-crafthost

One Claude Code launcher, one file per profile. `claude-crafthost` with no name
starts the crafthost profile. `claude-mac` is `claude-crafthost mac`.

```bash
claude-crafthost --list
claude-crafthost --check mac
claude-crafthost mac
```

`claude-oralpro-sheets-worker` — profilo `oralpro-sheets-worker`: esecutore sulle copie OralPro (lettura, diagnostica, scrittura se chiesta). Proxy crafthost.

`claude-oralpro-sheets-worker-mac` — stesso worker, LLM Ollama locale (`qwen3.5:9b-mlx`, come `claude-mac`). Non sostituisce `oralpro-sheets-worker`.

A profile is a shell file in `profiles/`. Copy `profiles/mac` and change the
models. `claude-crafthost <name>` picks it up. Nothing else to register.

| Field | Meaning |
|---|---|
| `CFG_NAME` | Config dir `~/.claude-<name>`. Transcripts stay per profile. |
| `SESSION` | tmux prefix, `a-mac` or `a-local`. |
| `BASE_URL` | Anthropic-compatible endpoint. |
| `AUTH` | `ollama`, `keychain:<service>`, or `file:<path>`. The token is never in the file. |
| `OPUS` `SONNET` `HAIKU` | Model ids for the three Claude slots. |
| `ALIASES` | Optional Ollama aliases: `name\|base\|num_ctx`, space-separated. |
| `LIGHT` | Comma-separated tools to drop. Agent stays on: the Qwen 3.5 lanes handle subagents. |
| `SIMPLE` | `1` sets the short system prompt for the local lanes. |
| `CLEAR_API_KEY` | `1` for a local Ollama endpoint, so the main profile's key does not win. |

One agent per tmux session: `lib/tmux-agent.sh` is the single place that names
sessions (`<prefix>-<dir>`, then `-2`, `-3` when a client is attached). Plain
`claude` is `bin/claude-main`, called by the `claude()` function in `~/.zshrc`;
the profile launchers use the same library.

Installed copies are symlinks to `bin/`. Edit a profile here and the next
launch uses it.

`proxy-local` and `proxy-nebula` are the Langfuse proxy with the same key as
`crafthost`. Only the URL changes: `127.0.0.1:8000` on crafthost,
`100.114.143.23:8000` from nebula. A machine whose
`~/.config/claude-local/default` names a profile uses that profile when
`claude-crafthost` is started with no name.
