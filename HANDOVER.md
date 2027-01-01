# Handover

Last updated: 2027-01-01. Read this first, then [SPEC.md](SPEC.md) and [docs/adr](docs/adr/README.md).

## Where it stands
Version 0.1.0 is built as one Blood executable, `llm-cli-router`. It is not running now. A private GitHub repository `llm-cli-router` holds the source; the binary is not committed.

It fronts the four local AI CLI providers (Claude, Devin, OpenCode, Grok) natively: the router speaks each CLI's wire protocol and reads its local CLI login in Blood. There is no Node or `.mjs` at runtime, no external `--serve` client process, no provider API key and no caller key; trust is loopback only. OpenAI-compatible local providers can still be listed with a `base_url` and `kind: openai` if present. Model ids are `provider/model`, OpenRouter style. Ids and naming are `llm-cli-router` everywhere (binary, package, docs).

## Tested on 2027-01-01
- `blood check`, `blood lint` (0 findings) and `blood test` (37 tests) cover router behaviour in `src/*_tests.blood`: routing and model swap, catalog replies, YAML config, excludes and the 24-hour model cache, streaming and tool calls, translation for all four native providers and fake-upstream calls for Claude, OpenCode, Grok and Devin. The old Python test files are removed.
- Live calls through the built router with the real local logins: `opencode/deepseek-v4.1-flash`, `claude/claude-sonnet-5-5`, `grok/grok-4.7` and `devin/swe-2-flash-medium` (the only Devin model in `config.yaml`, free) all answered `ok`.
- Live multi-turn tool-call tests passed on all four providers: `devin/swe-2-flash-medium` (non-stream and stream; `mul` 6*7 -> tool result -> `42`), `opencode/deepseek-v4.1-flash` (`add` 2+2 -> `4`), `claude/claude-haiku-5-5` (`add` 2+3 -> `5`), and `grok/grok-4.7` (`add` 2+3 -> `5`).
- Earlier end-to-end checks with fake upstreams stood: byte-exact passthrough for OpenAI-native providers, tool calls, streaming, wrong-input errors, catalog endpoints, no-key loopback access, and each CLI provider's path, bare model name and local credential with no caller key.
- Reference-client caveats still apply: streamed tool calls arrive in one terminal chunk, no reasoning field is forwarded, Devin usage is always zeros, session headers matter only for opencode, Claude OAuth calls consume the subscription and the router adds the billing block itself (do not replace `system[0]`), and a stray provider API-key env var overrides the subscription login.

## Not tested
- Automatic token refresh: credentials are read from the local CLI stores and refresh tokens are kept, but the router does not refresh an expired token yet.
- `"network": true`, Linux, running for days.

## Deploy state (2027-01-02)
- The repository `muthuishere/llm-cli-router` is public (MIT, `LICENSE`) and the docs site is GitHub Pages from `/docs`: https://muthuishere.github.io/llm-cli-router/ . The gateway itself is still loopback-only; no public endpoint is hosted (ADR 0010).
- `./deploy.sh` is the single shell script for the full flow: Blood fetch/check/lint/test/build, npm package staging and smoke test, making the repo public, enabling Pages, npm onboarding via the `npm-onboarding` skill, tag/release workflow and npm verification. `SKIP_NPM=1 ./deploy.sh` runs everything except the interactive first npm publish.
- Tag `v0.1.0` is pushed; the GitHub release `v0.1.0` exists with `llm-cli-router-darwin-arm64` and `SHA256SUMS.txt`.
- CI (`.github/workflows/ci.yml` and the release workflow check/test/build stage) passed with Blood tests and the npm package smoke test. The workflows no longer call the removed Python tests.
- npm publish is the only remaining deploy step: it failed with E404 because npm only allows a Trusted Publisher for an existing package. The npm onboarding skill (`npm-onboard.sh check --dir .`) reports the repo ready and the next step `first`; its dry run copies the package to a temp dir at version `0.0.1`, runs `npm publish --provenance=false --access public`, then `npm trust github llm-cli-router --file release.yml --repo muthuishere/llm-cli-router --allow-publish`. By npm policy and the skill, that first publish opens npm's own sign-in/2FA prompt in an owner terminal (`--yes`), which an agent must not run. No npm token and no deemed-company token is used or read. After that, `gh workflow run release.yml -f tag=v0.1.0` publishes `0.1.0` with OIDC provenance.

## Start it
```sh
~/muthu/gitworkspace/blood-router/llm-cli-router    # reads ~/.config/llmclirouter/config.yaml
```
No key environment variable and no client processes are needed. Open http://127.0.0.1:4141.

## Files
| File | What it does |
|---|---|
| `src/route.blood` | Picks the provider, swaps the model name, catalog replies, excludes |
| `src/main.blood` | YAML/JSON config, model cache, startup, endpoints, forwarding |
| `src/keys.blood` | Local CLI credential loading (no provider API keys, no caller key) |
| `src/native.blood` | Claude, Devin, OpenCode and Grok protocols, translation and upstream calls |
| `src/page.blood` | The connect page |
| `src/*_tests.blood` | `blood test` suites: routing, catalog, config/cache, native translation and fake upstreams |
| `blood-lint.json` | Allows the intentional catch-fallback and clone lint advice |
| `config.yaml` | Provider kinds (`claude`, `devin`, `opencode`, `grok`), excludes, port (also copied to `~/.config/llmclirouter/config.yaml`) |

## Next steps
1. Automatic OAuth token refresh for Claude, OpenCode and Grok (refresh tokens are already loaded; one in-flight refresh per provider is the target design).
2. Owner to decide whether the repo is public and whether it gets a public address. Before any public address: HTTPS in front, per-person keys and spending limits (ADR 0009).

## Good to know about Blood
- Every route needs its own number, even for an alias of the same endpoint. That is why `ALIAS` exists.
- `http.Client.Live` refuses plain HTTP and private addresses. Local providers need `http.Client.Reactor` with both allowed.
- JSON cursor offsets are relative. `find_model` uses `std.json.Pull` to get positions in the whole body.
- A request to an unreachable OpenAI-native provider returns a plain-text 502 written by Blood's proxy.
- YAML nodes are a flat tape: use `Doc.next_child(parent, cur)` inside a sequence, not `next_sibling`.
- The installed version is 0.0.30. Rerun `blood check`, `blood lint` and `blood test` after any Blood upgrade.
