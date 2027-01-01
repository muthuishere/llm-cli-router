# Contributing

Thanks for helping. This is a small Blood project; the contract lives in [SPEC.md](SPEC.md) and the reasons behind it in [docs/adr](docs/adr/README.md). Read both before changing behaviour.

## Setup

- Install **Blood 0.0.30** (the version the project is built and tested with; `blood --version`).
- Clone the repo. The Blood packages in `package.blood` are synced by the `blood` CLI. The npm package in this repo has no dependencies (so no lockfile); `package.json` and `npm/` exist only to distribute the built binary.
- Node is needed only for `tests/decompile_chain.py`, which drives the external `--serve` direct-client scripts. Those scripts are **not** in this repository.

## Build and test

Run these from the repo root:

```sh
blood build -o llm-cli-router                          # binary is gitignored
blood check                                            # type/parse check
blood test                                             # 11 unit tests in src/route_tests.blood
blood lint                                             # currently 0 findings
python3 tests/acceptance.py ./llm-cli-router          # spec against a fake provider
python3 tests/config_yaml.py ./llm-cli-router         # YAML config, excludes, model cache
python3 tests/decompile_chain.py ./llm-cli-router     # router -> four Node CLI clients -> fake upstream
```

- The Python tests use fake providers and fake keys, so they cost nothing and need no real credentials.
- `tests/decompile_chain.py` needs Node and the four `*-direct-client.mjs` scripts. It defaults to `~/muthu/deemwarworkspace/decompile`; pass another directory as the second argument (`python3 tests/decompile_chain.py ./llm-cli-router /path/to/decompile`).
- After editing `.blood` files run `blood check` and `blood test`. After a Blood upgrade, rerun everything: Blood has no backward compatibility before 1.0.
- `node npm/prepare.mjs && npm run test:npm` stages the built binary into the npm package and smoke-tests the packed tarball (macOS arm64 only).

## CI, release and npm

- `.github/workflows/ci.yml` runs on push and pull request on `macos-15` (GitHub's arm64 runner): installs Blood 0.0.30, runs `blood pkg fetch`, `blood check`, `blood lint`, `blood test`, builds, and runs the npm package smoke test. All tests are Blood tests in `src/*_tests.blood`; there is no Python harness and no Node provider runtime.
- `.github/workflows/release.yml` runs for `vX.Y.Z` tags (or `workflow_dispatch` with a `tag` input). It checks the tag equals the `package.blood` version, tests and builds, creates or updates the GitHub release with `llm-cli-router-darwin-arm64` and `SHA256SUMS.txt`, then publishes `llm-cli-router` to npm with Trusted Publishing (OIDC; GitHub environment `npm`; no npm token stored).
- The npm package ships the macOS arm64 binary inside the tarball (`package.json` sets `os: darwin`, `cpu: arm64`); `npm/bin/llm-cli-router.js` launches it. Nothing is downloaded on install.
- First publish is manual, because npm only accepts a Trusted Publisher for a package that already exists: follow the `npm-onboarding` skill (`npm-onboard.sh check --dir .`, then in an owner terminal `npm-onboard.sh first --dir . --version 0.0.1 --yes`, which publishes by hand and runs `npm trust github llm-cli-router --file release.yml --repo muthuishere/llm-cli-router --allow-publish`). The owner runs that once because npm itself asks for sign-in and 2FA; no npm token is stored or borrowed. Then `gh workflow run release.yml -f tag=v0.1.0` publishes through OIDC with provenance.
- Run `blood check`, `blood lint` and `blood test` before pushing. `v0.1.0` is tagged and its GitHub release has the darwin-arm64 binary and `SHA256SUMS.txt`; the npm publish step still needs the first manual publish above.
- Licensed MIT (`LICENSE`); the source repository and docs (GitHub Pages from `/docs`) are public. Run `./deploy.sh` for the repeatable check/build/release/Pages/npm onboarding flow; `SKIP_NPM=1 ./deploy.sh` skips the interactive npm first publish.

## Adding a provider, route, or config change

- **Remote OpenAI-compatible provider**: add an entry under `providers` in [`config.yaml`](config.yaml) with `name`, `base_url`, and `api_key_env` when it needs a key. Leave `api_key_env` out for a local server that needs no key. `models` is optional; without it the list is read from `GET {base_url}/models` and cached for a day. No code change is needed for a plain OpenAI-compatible provider.
- **Config schema**: parsing and provider startup are in `src/main.blood` (`ConfigFile`, `parse_yaml_config`, `open_providers`); routing, model-name rewriting and catalog replies are in `src/route.blood`. Keep YAML and JSON on the same fields.
- **Key loading**: all secrets are read through `load_key` in [`src/keys.blood`](src/keys.blood). Do not add another secret-reading path.
- **Routes**: endpoints are registered in `Exchange.Front` in `src/main.blood`. Every route needs its own route id (the `/api/v1` alias uses the same ids shifted by `ALIAS`), and `/v1` and `/api/v1` must stay equivalent. `/` is rendered by `src/page.blood`.
- **Native CLI providers** ([ADR 0008](docs/adr/0008-native-cli-providers.md), accepted, not built yet): a provider is a new module in `src/` that speaks the CLI's wire protocol and reads its local credential in Blood, with fake-upstream tests and no Node in the tests. When one lands, update its config shape, `config.yaml`, tests, and the sidecar instructions in the README.
- **Network idioms**: local HTTP providers need `http.Client.Reactor` with `with_allow_http(true).with_allow_private_ips(true)`; `http.Client.Live` refuses plain HTTP and private addresses. Request bodies are rewritten byte-exactly except for the top-level `model` string; do not parse and re-encode the whole body.
- **Tests**: add a unit test in `src/route_tests.blood` for pure routing/rewrite/catalog logic, and extend the Python suite when behaviour visible to callers changes. Keep `tests/acceptance.py` usable against the built executable alone.

## ADR and SPEC expectations

- A feature on the "Not in this version" list in [SPEC.md](SPEC.md#not-in-this-version) — per-person keys, usage limits, billing, fallback to another provider, a dashboard, or translating providers that do not speak the OpenAI API — needs a new ADR first (see the consequence in [ADR 0001](docs/adr/0001-what-this-project-is.md)). The same applies to anything on ADR 0001's "it is not" list.
- To change a decision, add a numbered ADR in `docs/adr/`, mark the old one as replaced, and add the new entry to `docs/adr/README.md`.
- Update [SPEC.md](SPEC.md) when a rule, endpoint, config field or error behaviour changes, and [HANDOVER.md](HANDOVER.md) when the current status, tested surface or next steps change.
- Do not silently rewrite [TERMS.md](TERMS.md) or [PRIVACY.md](PRIVACY.md); changes to their legal meaning should be explicit and called out.
- Keep the code small enough to read in one sitting (ADR 0001) and update docs in the same change as the code.

## Secrets and repository hygiene

- Never commit keys, tokens, session files, or `.env` files (`*.env` is gitignored). Tests use fake credentials and stub upstreams only.
- `config.yaml` never stores secrets or even a key variable name; local CLI login stores are read by `src/keys.blood`. Real credential values do not belong in issues, docs, tests or logs.
- The built `llm-cli-router` binary is gitignored; do not commit it.
- Do not put secrets in commit messages or PR descriptions.

## Code style and conventions

Follow the surrounding Blood code; `blood guide` and `blood guide std` are the reference for syntax and stdlib types.

- 4-space indentation, `///` doc comments on declarations that need explanation, `priv` on internal items, and names in `snake_case`.
- Error replies use the OpenAI error shape (`refuse(status, code, message)` in `src/main.blood`); provider errors and streams are passed through unchanged.
- Keep rules from SPEC.md cited in comments where the code enforces a numbered rule.
- Keep the connect page at `/` static with no external scripts, fonts or trackers (see [PRIVACY.md](PRIVACY.md)).
- Prefer a small, explicit change over a new abstraction; no new dependency without an ADR that accepts it.
