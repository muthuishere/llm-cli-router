# Handover

Last updated: 2027-01-01. Read this first, then [SPEC.md](SPEC.md) and [docs/adr](docs/adr/README.md).

## Where it stands
Version 0.1.0 is built and working: one 3.8 MB macOS arm64 executable, `llm-cli-router`. It is not running now. A private GitHub repository `llm-cli-router` holds the source; the binary is not committed.

It fronts the four local AI CLI clients (Claude, Devin, OpenCode, Grok) through their own OpenAI-compatible `--serve` endpoints, with no provider API key needed, plus the usual remote providers when their keys are set. Model ids are `provider/model`, OpenRouter style.

## Tested on 2027-01-01
- `blood check`, `blood lint` (0 findings) and `blood test` (11 tests) pass.
- `tests/acceptance.py`: all checks pass with a fake provider — byte-exact forwarding, tool calls, streaming, 200 streams at once, 20 MB body, wrong keys and bad requests, plus the new catalog endpoints (`/v1/providers`, `/v1/models/providers`, `/v1/models/{provider}/{model}/endpoints`), a no-key provider and its 401/404 cases.
- `tests/config_yaml.py`: all pass — YAML config, `exclude.providers` / `exclude.models`, 24-hour model cache written and reused with the provider down.
- `tests/decompile_chain.py`: all pass — router → each client's `--serve` → fake upstream for claude, devin, opencode and grok, with the right path, bare model name, provider key and no caller key.
- Live: cache warmed from the running opencode and grok clients (40 and 4 models). One real call `opencode/deepseek-v4.1-flash` answered `ok` through the full chain. `opencode/step-5-preview-free`, `longcat-2.5-free` and `cat-jam-free` were rejected by the Go backend with HTTP 400 ("Model ... isn't included in OpenCode Go") — the client's static list has stale free entries.
- Earlier v0.1.0 checks still stand: official OpenAI Python client works; real HTTPS reaches OpenAI, Anthropic, Gemini, DeepSeek and OpenRouter (fake keys were refused through the gateway); OpenRouter's public list loads at startup.

## Not tested
- A successful answer from claude, devin or grok through the router with real credentials (only fake upstreams so far).
- Model lists from OpenAI, Anthropic, Gemini and DeepSeek.
- `"network": true`, Linux, running for days.

## Start it
```sh
export LLM_CLI_ROUTER_API_KEY=YOUR_KEY_HERE     # the key your callers use
```
Start the local clients you want (ports as in the README), then:
```sh
~/muthu/gitworkspace/llm-cli-router/llm-cli-router        # reads ~/.config/llmclirouter/config.yaml
```
Open http://127.0.0.1:4141.

## Files
| File | What it does |
|---|---|
| `src/keys.blood` | `load_key`, the only place secrets are read |
| `src/route.blood` | Picks the provider, swaps the model name, catalog replies, excludes |
| `src/main.blood` | YAML/JSON config, model cache, startup, endpoints, forwarding |
| `src/page.blood` | The connect page |
| `config.yaml` | Every provider and model; `exclude` to leave some out (also copied to `~/.config/llmclirouter/config.yaml`) |
| `tests/acceptance.py` | Tests the executable against the spec |
| `tests/config_yaml.py` | YAML config, excludes, the model cache |
| `tests/decompile_chain.py` | Router → the four CLI clients → fake upstream |

## Next steps
1. Owner: replace `load_key` with your own key loading.
2. Make one small real call to claude, devin and grok (opencode is already proven live).
3. Owner to decide whether the repo is public and whether it gets a public address. Before any public address: HTTPS in front, per-person keys and spending limits (ADR 0005).
4. Optional: refresh the opencode client's free-model list with the decompile agent (the devin `--serve` defaultModel shadowing bug was fixed by decompile and the chain test now starts it without `--model`).
5. Optional: a provider concurrency cap in the router, or a refresh mutex in the clients, for their single-use OAuth refresh tokens.

## Good to know about Blood
- Every route needs its own number, even for an alias of the same endpoint. That is why `ALIAS` exists.
- `http.Client.Live` refuses plain HTTP and private addresses. Local providers need `http.Client.Reactor` with both allowed.
- JSON cursor offsets are relative. `find_model` uses `std.json.Pull` to get positions in the whole body.
- A request to an unreachable provider returns a plain-text 502 written by Blood's proxy.
- YAML nodes are a flat tape: use `Doc.next_child(parent, cur)` inside a sequence, not `next_sibling`.
- The installed version is 0.0.30. Rerun both test suites after any Blood upgrade.
