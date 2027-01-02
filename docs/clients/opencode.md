# Using llm-cli-router with OpenCode

OpenCode supports custom OpenAI-compatible providers in `~/.config/opencode/opencode.json` (or a project-local `opencode.json` / `opencode.jsonc`).

## 1. Make sure llm-cli-router is running

```sh
llm-cli-router service install   # or run ./llm-cli-router in a terminal
curl -s http://127.0.0.1:4141/v1/providers
```

## 2. Add `llm-cli-router` to `~/.config/opencode/opencode.json`

Run the built-in configurator (reads live models from the running router and merges into `~/.config/opencode/opencode.json` without overwriting other providers):

```sh
llm-cli-router configure opencode
```

Or merge the `providers` block below manually into your `~/.config/opencode/opencode.json`:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "model": "llm-cli-router/devin/swe-2-flash-medium",
  "providers": {
    "llm-cli-router": {
      "name": "llm-cli-router",
      "npm": "@ai-sdk/openai-compatible",
      "options": {
        "baseURL": "http://127.0.0.1:4141/v1",
        "apiKey": "none"
      },
      "models": {
        "devin/swe-2-flash-medium": {
          "name": "Devin SWE 2 Flash (free)",
          "limit": { "context": 128000, "output": 8192 }
        },
        "opencode/deepseek-v4.1-flash": {
          "name": "DeepSeek v4.1 Flash (OpenCode)",
          "limit": { "context": 128000, "output": 8192 }
        },
        "claude/claude-sonnet-5-5": {
          "name": "Claude Sonnet 5.5 (local CLI)",
          "limit": { "context": 200000, "output": 16384 }
        },
        "grok/grok-4.7": {
          "name": "Grok 4.7 (local CLI)",
          "limit": { "context": 128000, "output": 8192 }
        }
      }
    }
  }
}
```

> **Note on schema:** OpenCode's current schema (`https://opencode.ai/config.json`) uses top-level `"providers"` (`"provider"` is a deprecated alias) with `"npm": "@ai-sdk/openai-compatible"` and `"options": { "baseURL", "apiKey" }`. Because `llm-cli-router` does not require an API key on loopback, `"apiKey": "none"` is sufficient — no `opencode auth login` step is needed.

## 3. Select a model in OpenCode

Start OpenCode and switch models with `/models`, or pass a model directly:

```sh
opencode --model llm-cli-router/devin/swe-2-flash-medium
```

## Optional: populate all router models automatically

To list every model currently exposed by `llm-cli-router` in OpenCode's `models` object format:

```sh
curl -s http://127.0.0.1:4141/v1/models \
  | python3 -c 'import json,sys; d=json.load(sys.stdin)["data"]; print(json.dumps({m["id"]: {"name": m["id"]} for m in d}, indent=2))'
```

Paste the output into `providers["llm-cli-router"].models` in `~/.config/opencode/opencode.json`.

## Troubleshooting

- **Model rejected with HTTP 404 (`model_not_found`):** The key inside `models` must include the router's `<provider>/` prefix (for example `"devin/swe-2-flash-medium"`, not `"swe-2-flash-medium"`).
- **Upstream HTTP 401 (`OAuth access token has been revoked`):** Re-authenticate the underlying CLI (e.g. `claude login`, `opencode auth login`) and restart the router (`llm-cli-router service install` reloads it).
- **No recursive loop:** Even when `opencode` is enabled inside `llm-cli-router`, the router speaks directly to OpenCode's upstream endpoints rather than invoking the local `opencode` binary.
