# llm-cli-router spec

One executable, written in Blood, named `llm-cli-router` everywhere (binary, package and docs). It runs on a port and gives people one loopback address in front of the local AI CLI providers (Claude, Devin, OpenCode, Grok), in the style of OpenRouter. Callers use any OpenAI client. There is no Node process, no `.mjs` runtime, no external `--serve` client, no provider API key and no caller API key.

## Decisions from the owner
1. Runs on a port, as a single Blood executable. It holds the native provider protocols itself; the old Node `--serve` clients are reference only.
2. OpenRouter style: the model name is `provider/model`.
3. Replies are OpenAI compatible: `/v1/chat/completions` (and `/v1/responses` where available), streaming SSE, tool calls and usage.
4. No caller key and no provider API keys. Trust is loopback only: anyone who can reach the loopback port can call it, so it binds this machine only unless `network` is true.
5. Provider credentials come only from the local CLI logins already on this machine (Claude OAuth, Devin `credentials.toml`, OpenCode SQLite OAuth, Grok `auth.json`). The config file never holds a key or a key's variable name.
6. Custom providers can be listed in a config file by provider kind (`claude`, `devin`, `opencode`, `grok`, or an OpenAI-compatible local `base_url` where kept). No `api_key_env` field.
7. OpenAI-native providers keep byte-exact pass-through; native CLI provider kinds translate the OpenAI request to the provider's wire protocol and translate the reply (streamed or not) back to OpenAI's shape.
8. A page shows other people how to connect.
9. It runs on this Mac. Putting it on the internet or GitHub needs the owner's yes.
10. One config file at `~/.config/llmclirouter/config.yaml` lists every provider kind. Leaving a provider or a model out is an `exclude` edit, not writing it from scratch.
11. A provider's models are listed from its own catalogue when the config does not give them, and cached for a day.

## Endpoints
No endpoint needs an API key.

| Method | Path | Result |
|---|---|---|
| GET | `/` | How to connect: curl, Python, JavaScript, tool calling |
| GET | `/healthz` | `ok` |
| GET | `/v1/models` | Models of every provider that is ready, as `provider/model` |
| GET | `/v1/models/providers` | Each model name with every provider that lists it |
| GET | `/v1/models/{provider}/{model}/endpoints` | One model's endpoints, in OpenRouter's shape |
| GET | `/v1/providers` | Every configured provider, `available` and `model_count` |
| POST | `/v1/chat/completions` | OpenAI-compatible chat: pass-through or translated; streaming SSE, tool calls and usage |
| POST | `/v1/responses` | Forwarded or translated, if the provider supports it |
| POST | `/v1/embeddings` | Forwarded, if the provider has it |

`/api/v1/...` is the same as `/v1/...`.

## Rules
- R1. For OpenAI-native providers only the top-level `model` value changes; every other byte of the body is forwarded as sent. For native CLI provider kinds (`claude`, `devin`, `opencode`, `grok`), the OpenAI body is translated to that provider's protocol and its reply is translated back to OpenAI's JSON or SSE chunks, keeping streaming, tool calls and usage.
- R2. For OpenAI-native providers the provider's status and body come back unchanged, including its errors. Streams arrive piece by piece. For native kinds the translated answer uses OpenAI's shape and streaming chunks are sent as they arrive.
- R3. `provider/model` goes to that provider. An unknown prefix goes to the provider named `openrouter`, if there is one; otherwise it is a 404. There is no automatic retry with another provider.
- R4. There is no caller key, so no caller credential is sent to a provider. Provider credentials are read only from the local CLI logins, are never sent to a caller, never printed and never put on the page.
- R5. The gateway's own errors use OpenAI's error shape: 400 bad body, 404 unknown model or path. An unreachable provider gives a plain-text 502, because Blood's streaming proxy writes that reply itself.
- R6. It does not start without any configured provider. A provider whose local CLI credential cannot be found is listed with `available:false` and skipped with a note; that is not a startup failure.
- R7. Listens on this machine only (`127.0.0.1`), unless `network` is true in the config.
- R8. Request bodies up to 32 MB.
- R9. An OpenAI-compatible provider entry with a `base_url` needs no provider key and its requests carry no `Authorization` header. Native kinds use their local CLI login; the CLI's own environment overrides still apply, as they do for the CLI.
- R10. `exclude.providers` drops a provider from every list and from routing. `exclude.models` drops `provider/model`, or a bare model name from every provider.
- R11. A provider without a `models` list gets its catalogue from its own source: `GET {base_url}/models` for an OpenAI-compatible entry and for Grok (cached for 24 hours in `~/.cache/llmclirouter/<provider>.json`, `$XDG_CACHE_HOME` when set; a fresh cache is used without a live read, a stale cache only when the live read fails), and OpenCode's built-in 40-model protocol table. Ids are stripped of their own prefix.

## Config: `~/.config/llmclirouter/config.yaml` (else `./config.yaml`)
YAML or JSON, same fields. With no argument the gateway reads the user config first.
```yaml
port: 4141
network: false
exclude:
  providers: [devin]                   # left out completely
  models: [grok/grok-4.6, kimi-k3]     # provider/model, or a bare name everywhere
providers:
  - name: claude
    kind: claude
    models: [claude-sonnet-5-5, claude-opus-5-5]
  - name: devin
    kind: devin
    models: [gpt-6-sol-medium, swe-2-high]
  - name: opencode
    kind: opencode                     # no models: read from its catalogue and cached
  - name: grok
    kind: grok
```
`kind` selects the provider implementation (`claude`, `devin`, `opencode`, `grok`, or `openai` for a local OpenAI-compatible `base_url` if kept). `models` is optional; without it the list is read from the provider's catalogue and cached for a day. `exclude` is optional. Comments and empty lists are fine. There is no `api_key_env` field and no key or key name is stored in the file.

## Not in this version
Caller keys, per-person keys, provider API keys, usage limits, billing, fallback to another provider, a dashboard, and external Node/`--serve` client processes.

## Acceptance checks
Run:
```sh
blood check
blood lint
blood test
blood build -o llm-cli-router
```
The tests live in `src/*_tests.blood` and run under `blood test`: routing and model swap, catalog endpoints, YAML config with excludes and the model cache, streaming and tool calls, and fake-upstream protocol tests for each native provider. They use fake providers, so they need no real credential and cost nothing. No Python tests or live socket are required.
