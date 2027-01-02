# llm-cli-router

An OpenRouter-style gateway in one Blood executable. One loopback address in front of the local AI CLI logins (Claude, Devin, OpenCode, Grok). It holds the native provider protocols itself: there is no Node or `.mjs` at runtime, no external `--serve` client process, no provider API key and no caller API key. Docs site: <https://muthuishere.github.io/llm-cli-router/>. What it must do is in [SPEC.md](SPEC.md); what it is, what it is not and why are in [docs/adr](docs/adr/README.md). Current status is in [HANDOVER.md](HANDOVER.md).

**Before you use it:** this tool sends requests through AI subscriptions logged in to CLI and desktop apps. Anthropic explicitly does not permit routing Claude Free, Pro, Max or Ultra subscription credentials through third-party tools ([Claude Code legal and compliance](https://code.claude.com/docs/en/legal-and-compliance)), so a Claude account used this way can be limited, suspended or banned. Other providers have their own terms that may also restrict this use; check each one. Read [TERMS.md](TERMS.md) and [PRIVACY.md](PRIVACY.md), and accept that risk. The software comes with no warranty.

## Status

Version 0.2.0. Currently a single executable built with Blood 0.0.30, verified on **macOS arm64**; Linux is untested. No binary is committed to the repository.

The four CLI providers (Claude, Devin, OpenCode, Grok) are native in-router providers written in Blood ([ADR 0008](docs/adr/0008-native-cli-providers.md)); the router reads each CLI's local login and speaks its wire protocol itself. There is no caller key and no provider API key; trust is loopback only ([ADR 0009](docs/adr/0009-no-keys-loopback-trust.md)).

This is experimental, self-hosted software, not production-hardened: no usage limits and loopback trust only. What it is and is not is in [ADR 0001](docs/adr/0001-what-this-project-is.md); the full contract is [SPEC.md](SPEC.md); current test status is [HANDOVER.md](HANDOVER.md).

## Quick start

Build (requires Blood 0.0.30; after building there is no runtime to install):

```sh
blood build -o llm-cli-router
./llm-cli-router            # reads ~/.config/llmclirouter/config.yaml
```

With no argument the gateway reads `~/.config/llmclirouter/config.yaml` when it exists, else `./config.yaml`; pass another config path as the first argument. It starts when at least one provider is ready. Open http://127.0.0.1:4141 to see how to connect. It listens on loopback only unless `network: true` is set in the config. Provider credentials come only from the local CLI logins already on this machine (Claude OAuth, Devin `credentials.toml`, OpenCode SQLite OAuth, Grok `auth.json`); a provider whose login cannot be found is shown as `available:false` and skipped. There is no caller key: anyone who can reach the loopback port can call the gateway.

On macOS arm64 the same binary is packaged for npm as `llm-cli-router` (`npm install -g llm-cli-router`) once a release has been published by the release workflow; until then build from source. See [CONTRIBUTING.md](CONTRIBUTING.md#ci-release-and-npm) for the release steps and required npm settings.

## Config
`~/.config/llmclirouter/config.yaml` (or `./config.yaml`); JSON works too. Every provider is included by default; leave things out with `exclude`:
```yaml
port: 4141
network: false
exclude:
  providers: [devin]                 # whole provider
  models: [grok/grok-4.6, kimi-k3]   # provider/model, or a bare model name everywhere
providers:
  - name: claude
    kind: claude
  - name: devin
    kind: devin
  - name: opencode
    kind: opencode
  - name: grok
    kind: grok
```
`kind` selects the native provider (`claude`, `devin`, `opencode`, `grok`), or `openai` with a local `base_url` for an OpenAI-compatible server (no key). Previous `--serve` entries and `api_key_env` fields are gone. `claude` and `devin` keep short model lists in [config.yaml](config.yaml); OpenCode uses its built-in 40-model protocol table, and Grok reads `GET <base>/models` and caches it for a day in `~/.cache/llmclirouter/` (falling back to its known four models when offline). Add a provider by adding it to `providers` and restarting.

## Catalog endpoints
- `GET /v1/models` — ready providers' models as `provider/model`
- `GET /v1/providers` — providers with `available` and `model_count`
- `GET /v1/models/providers` — each bare model with the providers that offer it
- `GET /v1/models/{provider}/{model}/endpoints` — OpenRouter's endpoints shape

`/api/v1/...` is the same as `/v1/...`. `/v1/chat/completions` (plus `/v1/responses` and `/v1/embeddings` where available) keeps streaming SSE, tool calls and usage; OpenAI-native providers are passed through byte-exactly apart from the model name, native CLI kinds are translated to and from OpenAI's shape.

## Caveats from the reference clients
- Streamed tool calls from native providers arrive in one terminal chunk (the whole `tool_calls`), not as incremental argument fragments.
- No reasoning field is forwarded.
- Devin usage is always zeros.
- Session headers only matter for opencode.
- Claude OAuth calls consume the subscription; the client adds the billing block itself — do not replace `system[0]`.
- The router reads the local CLI login tokens at startup; automatic token refresh is not wired yet, so if a login expires run the CLI login again and restart.
- A stray provider API-key env var overrides the subscription login. Check the CLI's own `--whoami` and the env before live runs.
- OpenCode's static list still has stale free models; some free entries are rejected upstream with HTTP 400 ("Model ... isn't included in OpenCode Go").

## Build and test
```sh
blood check
blood lint
blood test
blood build -o llm-cli-router
```
The tests are Blood tests in `src/*_tests.blood`: routing and model swap, catalog endpoints, YAML config, excludes and the model cache, streaming and tool calls, and fake-upstream protocol tests for the native providers. No Python harness and no live socket are needed.

## Docs

- [docs/clients/README.md](docs/clients/README.md) — client configuration guides: [OpenCode](docs/clients/opencode.md), [Karya](docs/clients/karya.md), [Pi](docs/clients/pi.md), [T3 Code](docs/clients/t3code.md)
- [SPEC.md](SPEC.md) — behaviour and config contract
- [HANDOVER.md](HANDOVER.md) — current status, tested/untested, next steps
- [docs/README.md](docs/README.md) — documentation index
- [docs/adr](docs/adr/README.md) — architecture decisions
- [CONTRIBUTING.md](CONTRIBUTING.md) — setup, tests, adding providers, conventions
- [TERMS.md](TERMS.md) and [PRIVACY.md](PRIVACY.md) — legal terms and data handling


## Run as a background service

`llm-cli-router` has a built-in service installer for **macOS** (per-user LaunchAgent `com.muthuishere.llm-cli-router`) and **Linux** (`systemd --user` unit `llm-cli-router.service`). It starts at login, restarts on exit, keeps the router on loopback, and preserves `CLAUDE_CONFIG_DIR` when set:

```sh
./llm-cli-router service install          # install and start (creates ~/.config/llmclirouter/config.yaml if missing)
./llm-cli-router service status           # check whether the service is running
./llm-cli-router service uninstall        # stop and remove the service
```

Aliases `install-service`, `uninstall-service`, and `service-status` also work. You can pass an explicit config path (`./llm-cli-router service install /path/to/config.yaml`) or override the binary path with `LLM_ROUTER_BIN`. On macOS, `scripts/install-macos-service.sh` remains available as a shell alternative that also copies `./llm-cli-router` into `~/.local/bin/llm-cli-router`.

## Client configuration guides

Auto-configure supported coding agents in one command (supports `--url`, `--model`, `--dry-run`):

```sh
./llm-cli-router configure karya          # connects Karya with dynamic model discovery
./llm-cli-router configure opencode       # merges provider into ~/.config/opencode/opencode.json
./llm-cli-router configure pi             # merges provider into ~/.pi/agent/models.json
./llm-cli-router configure t3code         # configures OpenCode for T3 Code + prints UI steps
```

Full per-client guides live in [docs/clients/](docs/clients/README.md):

- **[OpenCode](docs/clients/opencode.md)** — `llm-cli-router configure opencode` (writes `@ai-sdk/openai-compatible` provider in `~/.config/opencode/opencode.json`).
- **[Karya](docs/clients/karya.md)** — `llm-cli-router configure karya` (runs `karya connect llm-cli-router -no-key -url http://127.0.0.1:4141/v1` without `-model` so Karya dynamically discovers all models from `GET /v1/models` and caches them in `~/.karya/cache/models/llm-cli-router.json`).
- **[Pi (`pi-coding-agent`)](docs/clients/pi.md)** — `llm-cli-router configure pi` (writes `openai-completions` provider in `~/.pi/agent/models.json`).
- **[T3 Code](docs/clients/t3code.md)** — `llm-cli-router configure t3code` (connects via OpenCode provider) or OpenAI/Codex provider environment override (`OPENAI_BASE_URL=http://127.0.0.1:4141/v1`).

For Karya, set the default model in `~/.config/karya/providers.yaml`:

```yaml
model: llm-cli-router/devin/swe-2-flash-medium
```

Karya's `providers test` command currently rejects `noKey` local providers (tracked in https://github.com/muthuishere/karya/issues/19), but `karya -p "..."` and `KARYA_MODEL=llm-cli-router/<provider>/<model>` work correctly (verified).

## Deploy

`./deploy.sh` runs the repeatable flow: `blood pkg fetch/check/lint/test/build`, npm package staging and smoke test, making the repo public, enabling GitHub Pages from `/docs`, npm onboarding via the `npm-onboarding` skill, tag/release workflow and npm verification. Set `SKIP_NPM=1` to run everything except the interactive first npm publish. The docs site is https://muthuishere.github.io/llm-cli-router/ .

## Limits
Blood is pre-alpha, and its bindings to the AWS-LC TLS library are unaudited. Providers must support TLS 1.3. The gateway itself serves plain HTTP on loopback: keep it on loopback (`network: false`). Before any public address, it needs HTTPS in front, per-person keys and spending limits (ADR 0009); there are no usage limits today, so leave it on this machine.
