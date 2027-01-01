# 0008. The CLI clients live inside the router, written in Blood

- Status: accepted; replaces the local `--serve` provider wiring added with 0006/0007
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
- Provider kinds: `openai` (any OpenAI-compatible URL, as in ADR 0003) and the four
  native kinds `claude`, `devin`, `opencode`, `grok`. Native kinds have no `base_url`
  and no `api_key_env` by default (env overrides match the CLI's own).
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
  instructions go away when each native provider lands.
- A provider is added by writing its module in Blood, not by adding a dependency.
