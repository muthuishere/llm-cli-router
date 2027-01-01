# llm-cli-router spec

One executable, written in Blood. It runs on a port and gives people one address and one API key for many AI providers and local AI CLI clients, in the style of OpenRouter. Callers use any OpenAI client.

## Decisions from the owner
1. Runs on a port, as a single executable.
2. OpenRouter style: the model name is `provider/model`.
3. Replies are OpenAI compatible.
4. One fixed API key shared by all callers, for now.
5. No dependency on `sec`. The owner will add their own way to load keys, so all key reading is in `src/keys.blood` (`load_key`). Until then it reads environment variables.
6. Custom providers can be added in a config file. A provider without `api_key_env` needs no key (for example a local CLI client's OpenAI-compatible `--serve`).
7. Tool calling and everything else is passed through.
8. A page shows other people how to connect.
9. It runs on this Mac. Putting it on the internet or GitHub needs the owner's yes.
10. One config file at `~/.config/llmclirouter/config.yaml` lists every provider. Leaving a provider or a model out is an `exclude` edit, not writing it from scratch.
11. A provider's models are listed from its `/v1/models` when the config does not give them, and cached for a day.

## Endpoints
| Method | Path | Key needed | Result |
|---|---|---|---|
| GET | `/` | no | How to connect: curl, Python, JavaScript, tool calling |
| GET | `/healthz` | no | `ok` |
| GET | `/v1/models` | yes | Models of every provider that is ready, as `provider/model` |
| GET | `/v1/models/providers` | yes | Each model name with every provider that lists it |
| GET | `/v1/models/{provider}/{model}/endpoints` | yes | One model's endpoints, in OpenRouter's shape |
| GET | `/v1/providers` | yes | Every configured provider, `available` and `model_count` |
| POST | `/v1/chat/completions` | yes | Forwarded, streaming or not |
| POST | `/v1/responses` | yes | Forwarded, if the provider has it |
| POST | `/v1/embeddings` | yes | Forwarded, if the provider has it |

`/api/v1/...` is the same as `/v1/...`.

## Rules
- R1. Only the top-level `model` value changes. Every other byte of the body is forwarded as sent.
- R2. The provider's status and body come back unchanged, including its errors. Streams arrive piece by piece.
- R3. `provider/model` goes to that provider. An unknown prefix goes to the provider named `openrouter`, if there is one.
- R4. The caller's key is never sent to a provider, and a provider's key is never sent to a caller, printed or put on the page.
- R5. The gateway's own errors use OpenAI's error shape: 401 wrong key, 400 bad body, 404 unknown model or path.
  An unreachable provider gives a plain-text 502, because Blood's streaming proxy writes that reply itself.
- R6. It does not start without the caller key, or without any usable provider. A provider with a missing key is listed with `available:false` and skipped with a note.
- R7. Listens on this machine only, unless `network` is true in the config.
- R8. Request bodies up to 32 MB.
- R9. A provider without `api_key_env` is ready with no provider key. Its requests carry no `Authorization` header.
- R10. `exclude.providers` drops a provider from every list and from routing. `exclude.models` drops `provider/model`, or a bare model name from every provider.
- R11. A provider without a `models` list is read from `GET {base_url}/models`, stripped of its own prefix, and cached for 24 hours in `~/.cache/llmclirouter/<provider>.json` (`$XDG_CACHE_HOME` when set). A stale cache is used only when the live read fails.

## Config: `~/.config/llmclirouter/config.yaml` (else `./config.yaml`)
YAML or JSON, same fields. With no argument the gateway reads the user config first.
```yaml
port: 4141
network: false
api_key_env: LLM_CLI_ROUTER_API_KEY
exclude:
  providers: [devin, openai]          # left out completely
  models: [grok/grok-4.6, kimi-k3]     # provider/model, or a bare name everywhere
providers:
  - name: claude
    base_url: http://127.0.0.1:8799/v1
    models: [claude-sonnet-5-5, claude-opus-5-5]
  - name: opencode
    base_url: http://127.0.0.1:8786/v1   # no models: read from /v1/models and cached
  - name: local
    base_url: http://127.0.0.1:11434/v1
  - name: openai
    base_url: https://api.openai.com/v1
    api_key_env: OPENAI_API_KEY
```
`api_key_env` is the name of a key, never the key itself. Leave it out for a provider that needs no key. `models` is optional; without it the list is read from the provider and cached for a day. `exclude` is optional. Comments and empty lists are fine.

## Not in this version
Per-person keys, usage limits, billing, fallback to another provider, a dashboard, and translating providers that do not speak the OpenAI API.

## Acceptance checks
Run:
```sh
python3 tests/acceptance.py ./llm-cli-router          # spec, fake provider
python3 tests/config_yaml.py ./llm-cli-router         # YAML config, excludes, model cache
python3 tests/decompile_chain.py ./llm-cli-router     # router -> four CLI clients -> fake upstream
```
They use fake providers, so they need no real key and cost nothing.
