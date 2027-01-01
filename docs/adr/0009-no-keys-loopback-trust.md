# 0009. No keys: loopback trust, local CLI logins only

- Status: accepted; replaces 0005
- Date: 2027-01-01

## Context
The gateway now lives on the owner's Mac and fronts the local AI CLI providers
(Claude, Devin, OpenCode, Grok) directly, in Blood. The owner does not want a
caller API key, provider API keys in the config, or a secret loader at all: the
CLI logins already on the machine are the only credentials. The gateway is
useful only on loopback, where the person at the machine can already use those
logins.

## Decision
- There is no caller key. Every endpoint, including `/v1/models`, `/v1/providers`
  and `/v1/chat/completions`, answers without an `Authorization` header.
- There are no provider API keys and no `api_key_env` field in the config.
  Provider credentials are read only from the local CLI logins (Claude OAuth,
  Devin `credentials.toml`, OpenCode SQLite OAuth, Grok `auth.json`). The CLI's
  own environment overrides still apply, as they do for the CLI itself.
- Trust is loopback only. The gateway listens on `127.0.0.1` unless `network` is
  true. Anyone who can reach the loopback port can call it; that is the accepted
  trust model for this Mac.
- Provider credentials are never sent to a caller, never printed and never put
  on the page. The old `load_key` secret loader is not needed for a caller or
  provider key.
- A provider whose local CLI credential cannot be found is listed with
  `available:false` and skipped, never a startup failure.
- Before any public address, the gateway still needs HTTPS in front, per-person
  keys and spending limits. Opening it beyond loopback without those is not
  allowed.

## Consequences
- Callers copy one base URL and use any placeholder or no key in their OpenAI
  client.
- There is no way to cut off one caller or limit spending; the only boundary is
  the loopback port and the local CLI logins' own quotas.
- Removing `api_key_env` and the caller key simplifies config, page, errors and
  tests: there are no 401 paths and no keys to redact from logs.
- Publishing the repo or binding a public interface still requires a new ADR
  with HTTPS, per-person keys and limits. (Amended by 0010: the source repo and
  docs are public and Pages-hosted; binding a public interface still requires
  HTTPS, per-person keys and limits.)
