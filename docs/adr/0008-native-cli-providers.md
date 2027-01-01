# 0008. The CLI clients live inside the router, written in Blood

- Status: accepted; replaces the local `--serve` provider wiring added with 0006/0007
- Note: the local `--serve` wiring is replaced. There are no external Node/`--serve` client processes and no local client ports any more; the CLI clients live inside llm-cli-router as native Blood provider kinds. Provider credentials come only from the local CLI logins (see 0009), and no caller key or provider API key is used.
- Date: 2027-01-01

## Context
The direct clients for Claude, Devin, OpenCode and Grok were written as Node scripts
(`decompile/*finder/*.mjs`). At first llm-cli-router treated them as external local
providers, started by hand with `node ... --serve <port>`. The owner wants one
executable and one repo: no JS files, no Node processes, no local ports. The `.mjs`
files are reference only.

## Decision
- The router itself speaks each CLI provider's wire protocol and reads its local
  credential (Claude keychain/file OAuth, Devin `credentials.toml`, OpenCode SQLite
  OAuth, Grok `auth.json`), in Blood, under `src/`.
- Provider kinds: `openai` (a local OpenAI-compatible URL with `base_url`, no key, as
  in ADR 0003) and the four native kinds `claude`, `devin`, `opencode`, `grok`. Native
  kinds have no `base_url`, no `api_key_env` and no provider API key; they read the
  local CLI login, and the CLI's own environment overrides still apply to it.
- OpenAI requests (`/v1/chat/completions`, `/v1/responses`) are translated to the
  provider's native request and its reply (streamed or not) is translated back to
  OpenAI chunks in `Exchange.pipe_chunk`/reply code. OpenAI-native providers keep the
  byte-exact pass-through of ADR 0003.
- Credential refresh is per process now, so one in-flight refresh per provider is
  shared by all requests.
- A credential that cannot be found makes that provider unavailable, listed with
  `available:false` on `/v1/providers`, never a startup failure.

## Consequences
- One `llm-cli-router` binary; `config.yaml` lists only provider names
  (`kind: opencode`, `grok`, ...), excludes and port.
- Translation must keep tools, streaming and tool results working; each native
  provider needs its own protocol test with a fake upstream (no Node in the tests).
- The old `http://127.0.0.1:8799/v1` style entries and the README `node --serve`
  instructions are gone; `config.yaml` lists only `name`/`kind`, optional model lists,
  excludes and port.
- A provider is added by writing its module in Blood, not by adding a dependency.
- Amendment 2027-01-01: the first native port reads the stored access tokens and
  keeps each login's refresh token, but automatic refresh is not wired yet; if a
  login expires, run the CLI login again and restart the router.
