# llm-cli-router (`blood-router`)

An OpenRouter-style gateway in one executable, written in Blood. One address and one key in front of any OpenAI-compatible provider and the local AI CLI clients (Claude, Devin, OpenCode, Grok). What it must do is in [SPEC.md](SPEC.md); what it is, what it is not and why are in [docs/adr](docs/adr/README.md). Current status is in [HANDOVER.md](HANDOVER.md).

## Run
```sh
export BLOOD_ROUTER_API_KEY=YOUR_KEY_HERE          # the key your callers use
./blood-router                                     # reads ~/.config/llmclirouter/config.yaml
```
Open http://127.0.0.1:4141 to see how to connect. Remote providers without a key are skipped; the local CLI providers need no key.

### Local CLI providers (no API key)
The four direct clients each expose an OpenAI-compatible `--serve` on loopback. Start the ones you want, using these ports (8787 is taken on this Mac by `auth-proxy.mjs`):

```sh
D=~/muthu/deemwarworkspace/decompile
node $D/claudefinder/claude-direct-client.mjs --serve 8799
node $D/opencodefinder/opencode-direct-client.mjs --serve 8786
node $D/grokfinder/grok-direct-client.mjs --serve 8789
node $D/devinfinder/devin-direct-client.mjs --model gpt-6-sol-medium --serve 8788
```
Then `claude/claude-sonnet-5-5`, `opencode/deepseek-v4.1-flash`, `grok/grok-4.7`, `devin/gpt-6-sol-medium` all work through the router. The devin client's `--serve` currently needs `--model` until its defaultModel shadowing bug is fixed.

Notes from the clients' author:
- `tool_calls` come back in one terminal chunk, not as incremental argument fragments; no reasoning field is forwarded; devin usage is always zeros; session headers only matter for opencode.
- Claude OAuth calls consume the subscription; the client adds the billing block itself — do not replace `system[0]`.
- No client has a token-refresh mutex; avoid many requests at the same moment near token expiry, and do not run the real CLI and the router against the same account during a refresh.
- A stray provider API-key env var overrides the subscription login. Check `--whoami` and the env before live runs. Keep the clients on 127.0.0.1 (they have no auth).

## Config
`~/.config/llmclirouter/config.yaml` (or `./config.yaml`); JSON works too. Every provider and model is included by default; leave things out with `exclude`:
```yaml
exclude:
  providers: [devin]                 # whole provider
  models: [grok/grok-4.6, kimi-k3]   # provider/model, or a bare model name everywhere
```
Providers without `models` are read from their `/v1/models` and cached for a day in `~/.cache/llmclirouter/`. See [config.yaml](config.yaml) for every provider. Add a provider by adding it to `providers` and restarting.

## Load keys your own way
Replace the body of `load_key` in `src/keys.blood`. Nothing else reads a secret.

## Catalog endpoints
- `GET /v1/models` — ready providers' models as `provider/model`
- `GET /v1/providers` — providers with `available` and `model_count`
- `GET /v1/models/providers` — each bare model with the providers that offer it
- `GET /v1/models/{provider}/{model}/endpoints` — OpenRouter's endpoints shape

## Build and test
```sh
blood build -o blood-router
blood test
python3 tests/acceptance.py ./blood-router
python3 tests/config_yaml.py ./blood-router
python3 tests/decompile_chain.py ./blood-router
```

## Limits
Blood is pre-alpha, and its bindings to the AWS-LC TLS library are unaudited. Providers must support TLS 1.3. The gateway itself serves plain HTTP, so put HTTPS in front before using it beyond a trusted network. There are no usage limits: anyone with the key can spend your provider credit.
