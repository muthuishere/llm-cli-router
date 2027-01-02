# Client Configuration Guides

`llm-cli-router` exposes a single OpenAI-compatible API on loopback:

- **Base URL:** `http://127.0.0.1:4141/v1` (or `/api/v1`)
- **API key:** any placeholder string (e.g. `none`) — loopback trust, no key checked
- **Model IDs:** `<provider>/<model>` (for example `devin/swe-2-flash-medium`, `opencode/deepseek-v4.1-flash`, `claude/claude-sonnet-5-5`, `grok/grok-4.7`)

List the exact models currently available on your machine:

```sh
curl -s http://127.0.0.1:4141/v1/models | jq -r '.data[].id'
```

## Guides

Or run the built-in auto-configurator:

```sh
llm-cli-router configure karya
llm-cli-router configure opencode
llm-cli-router configure pi
llm-cli-router configure t3code
```

| Client | Guide | How it connects |
|---|---|---|
| **OpenCode** | [opencode.md](opencode.md) | `llm-cli-router configure opencode` (`~/.config/opencode/opencode.json`) |
| **Karya** | [karya.md](karya.md) | `llm-cli-router configure karya` (dynamic discovery via `karya connect`) |
| **Pi** (`pi-coding-agent`) | [pi.md](pi.md) | `llm-cli-router configure pi` (`~/.pi/agent/models.json`) |
| **T3 Code** | [t3code.md](t3code.md) | `llm-cli-router configure t3code` (via OpenCode provider) or OpenAI/Codex base URL override |

## Running the router in the background

Before using any of these clients day-to-day, install `llm-cli-router` as a per-user background service so `http://127.0.0.1:4141` is always up:

```sh
llm-cli-router service install
llm-cli-router service status
```

To remove it later:

```sh
llm-cli-router service uninstall
```
