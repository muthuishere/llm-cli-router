# Using llm-cli-router with Pi (`pi-coding-agent`)

The Pi coding agent reads custom OpenAI-compatible providers from `~/.pi/agent/models.json`.

## 1. Make sure llm-cli-router is running

```sh
llm-cli-router service install   # or run ./llm-cli-router in a terminal
curl -s http://127.0.0.1:4141/v1/providers
```

## 2. Configure `~/.pi/agent/models.json`

Run the built-in configurator (reads live models from the running router and merges into `~/.pi/agent/models.json` without overwriting other providers):

```sh
llm-cli-router configure pi
```

Or create/update `~/.pi/agent/models.json` manually with an `llm-cli-router` provider entry:

```json
{
  "providers": {
    "llm-cli-router": {
      "baseUrl": "http://127.0.0.1:4141/v1",
      "api": "openai-completions",
      "apiKey": "none",
      "models": [
        {
          "id": "devin/swe-2-flash-medium",
          "name": "Devin SWE 2 Flash (free)",
          "contextWindow": 128000,
          "maxTokens": 8192,
          "reasoning": false
        },
        {
          "id": "opencode/deepseek-v4.1-flash",
          "name": "DeepSeek v4.1 Flash (OpenCode)",
          "contextWindow": 128000,
          "maxTokens": 8192,
          "reasoning": false
        },
        {
          "id": "claude/claude-sonnet-5-5",
          "name": "Claude Sonnet 5.5 (local CLI)",
          "contextWindow": 200000,
          "maxTokens": 16384,
          "reasoning": false
        },
        {
          "id": "grok/grok-4.7",
          "name": "Grok 4.7 (local CLI)",
          "contextWindow": 128000,
          "maxTokens": 8192,
          "reasoning": false
        }
      ]
    }
  }
}
```

### Field notes

- **`baseUrl`**: Must end at `/v1` — do not include `/chat/completions` (Pi appends it automatically).
- **`api`**: Use `"openai-completions"` so Pi calls `POST /v1/chat/completions`, which works across all four native providers (`claude`, `devin`, `opencode`, `grok`).
- **`apiKey`**: `"none"` works directly because `llm-cli-router` uses loopback trust. If you prefer an environment variable, set `"apiKey": "$LLM_ROUTER_API_KEY"` and export `LLM_ROUTER_API_KEY=none`.
- **`models[].id`**: Must match the exact `<provider>/<model>` ID reported by `GET http://127.0.0.1:4141/v1/models`.

## 3. Select a model in Pi

1. Start Pi:
   ```sh
   pi
   ```
2. Run `/model` inside Pi to open the model picker (this also hot-reloads `~/.pi/agent/models.json` without restarting Pi) and select one of the `llm-cli-router` models.
3. Or list configured models from the CLI:
   ```sh
   pi --offline --list-models llm-cli-router
   ```

## Optional: generate the `models` array from the running router

```sh
curl -s http://127.0.0.1:4141/v1/models \
  | python3 -c 'import json,sys; d=json.load(sys.stdin)["data"]; print(json.dumps([{"id": m["id"], "name": m["id"], "contextWindow": 128000, "maxTokens": 8192, "reasoning": False} for m in d], indent=2))'
```
