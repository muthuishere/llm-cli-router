# llm-cli-router

An OpenRouter-style gateway in one executable, written in Blood. One address and one key in front of any OpenAI-compatible provider and the local AI CLI clients (Claude, Devin, OpenCode, Grok).

**Before you use it:** this tool sends requests through AI subscriptions logged in to CLI and desktop apps. Anthropic explicitly does not permit routing Claude Free, Pro, Max or Ultra subscription credentials through third-party tools ([Claude Code legal and compliance](https://code.claude.com/docs/en/legal-and-compliance)), so a Claude account used this way can be limited, suspended or banned. Other providers have their own terms that may also restrict this use; check each one. Read [TERMS.md](TERMS.md) and [PRIVACY.md](PRIVACY.md), and accept that risk. The software comes with no warranty.

## Status

Version 0.1.0. Currently a single executable built with Blood 0.0.30, verified on **macOS arm64**; Linux is untested. No binary is committed to the repository.

The CLI providers (Claude, Devin, OpenCode, Grok) currently work by fronting separate Node `--serve` sidecar scripts (see below). Native in-router CLI providers written in Blood are accepted in [ADR 0008](docs/adr/0008-native-cli-providers.md) but **not built yet**.

This is experimental, self-hosted software, not production-hardened: one shared caller key and no usage limits. What it is and is not is in [ADR 0001](docs/adr/0001-what-this-project-is.md); the full contract is [SPEC.md](SPEC.md); current test status is [HANDOVER.md](HANDOVER.md).

## Quick start

Build (requires Blood 0.0.30; after building there is no runtime to install):

```sh
blood build -o llm-cli-router
export LLM_CLI_ROUTER_API_KEY=YOUR_KEY_HERE          # the key your callers use
./llm-cli-router                                     # reads ~/.config/llmclirouter/config.yaml
```

With no argument the gateway reads `~/.config/llmclirouter/config.yaml` when it exists, else `./config.yaml`; pass another config path as the first argument. It will not start without the caller key or at least one ready provider. Remote providers without their key set are skipped; the local CLI providers need no key. Open http://127.0.0.1:4141 to see how to connect.

On macOS arm64 the same binary is packaged for npm as `llm-cli-router` (`npm install -g llm-cli-router`) once a release has been published by the release workflow; until then build from source. See [CONTRIBUTING.md](CONTRIBUTING.md#ci-release-and-npm) for the release steps and required npm settings.

Rename `YOUR_KEY_HERE` to whatever secret you choose — the caller sends it as `Authorization: Bearer YOUR_KEY`.

### Local CLI providers (today: Node `--serve` sidecars)

The four direct clients are separate Node scripts, not part of this repository. Each exposes an OpenAI-compatible `--serve` on loopback. Start the ones you want, using free ports matching `base_url` in your config (the example uses 8799/8786/8789/8788 because 8787 is taken by `auth-proxy.mjs` on the author's Mac):

```sh
D=~/muthu/deemwarworkspace/decompile
node $D/claudefinder/claude-direct-client.mjs --serve 8799
node $D/opencodefinder/opencode-direct-client.mjs --serve 8786
node $D/grokfinder/grok-direct-client.mjs --serve 8789
node $D/devinfinder/devin-direct-client.mjs --serve 8788
```

Then `claude/claude-sonnet-5-5`, `opencode/deepseek-v4.1-flash`, `grok/grok-4.7`, `devin/gpt-6-sol-medium` all work through the router. Point `D` at your own checkout of those scripts.

Notes from the clients' author:
- `tool_calls` come back in one terminal chunk, not as incremental argument fragments; no reasoning field is forwarded; devin usage is always zeros; session headers only matter for opencode.
- Claude OAuth calls consume the subscription; the client adds the billing block itself — do not replace `system[0]`.
- No client has a token-refresh mutex; avoid many requests at the same moment near token expiry, and do not run the real CLI and the router against the same account during a refresh.
- A stray provider API-key env var overrides the subscription login. Check `--whoami` and the env before live runs. Keep the clients on 127.0.0.1 (they have no auth).

## Config

`~/.config/llmclirouter/config.yaml` (else `./config.yaml`, or the path you pass); YAML or JSON with the same fields. Every provider and model is included by default; leave things out with `exclude`:

```yaml
exclude:
  providers: [devin]                 # whole provider
  models: [grok/grok-4.6, kimi-k3]   # provider/model, or a bare model name everywhere
```

Providers without `models` are read from their `/v1/models` and cached for a day in `~/.cache/llmclirouter/` (or `$XDG_CACHE_HOME/llmclirouter/`). See [config.yaml](config.yaml) for every provider. Add a provider by adding it to `providers` and restarting. Full field reference: [SPEC.md](SPEC.md).

## Load keys your own way

Replace the body of `load_key` in [`src/keys.blood`](src/keys.blood). Nothing else reads a secret; the config holds environment variable names, never keys.

## Endpoints

Model names are `provider/model`; the prefix picks the provider, and an unknown prefix goes to the `openrouter` provider when one is configured. `/api/v1/...` is the same as `/v1/...`.

| Method | Path | Key |
|---|---|---|
| GET | `/` (connect page) | no |
| GET | `/healthz` | no |
| GET | `/v1/models` — ready providers' models as `provider/model` | yes |
| GET | `/v1/providers` — providers with `available` and `model_count` | yes |
| GET | `/v1/models/providers` — each bare model with the providers that offer it | yes |
| GET | `/v1/models/{provider}/{model}/endpoints` — OpenRouter's endpoints shape | yes |
| POST | `/v1/chat/completions` — forwarded, streaming or not | yes |
| POST | `/v1/responses` — forwarded, if the provider has it | yes |
| POST | `/v1/embeddings` — forwarded, if the provider has it | yes |

Only the top-level `model` value is rewritten; the rest of the body, status codes, errors and streams pass through unchanged. See [SPEC.md](SPEC.md#rules) for the rules.

## Build and test

```sh
blood build -o llm-cli-router
blood check
blood test                                            # 11 unit tests
python3 tests/acceptance.py ./llm-cli-router          # spec, fake provider
python3 tests/config_yaml.py ./llm-cli-router         # YAML config, excludes, model cache
python3 tests/decompile_chain.py ./llm-cli-router     # router -> four Node CLI clients -> fake upstream
```

The tests use fake providers, so they need no real key and cost nothing. `tests/decompile_chain.py` additionally needs Node and the external direct-client scripts (it defaults to `~/muthu/deemwarworkspace/decompile`; pass the directory as a second argument).

## Docs

- [SPEC.md](SPEC.md) — behaviour and config contract
- [HANDOVER.md](HANDOVER.md) — current status, tested/untested, next steps
- [docs/README.md](docs/README.md) — documentation index
- [docs/adr](docs/adr/README.md) — architecture decisions
- [CONTRIBUTING.md](CONTRIBUTING.md) — setup, tests, adding providers, conventions
- [TERMS.md](TERMS.md) and [PRIVACY.md](PRIVACY.md) — legal terms and data handling

## Limits

Blood is pre-alpha, and its bindings to the AWS-LC TLS library are unaudited. Providers must support TLS 1.3. The gateway itself serves plain HTTP, so put HTTPS in front before using it beyond a trusted network. There are no usage limits: anyone with the key can spend your provider credit. Not in this version: per-person keys, usage limits, billing, fallback to another provider, a dashboard, and translating providers that do not speak the OpenAI API.
