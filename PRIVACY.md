# Privacy

## Short version

llm-cli-router runs on your machine. It has no analytics, telemetry or crash reporting, and it does not store your prompts or replies.

## What it handles

- **Caller key**: read from the environment variable named in the config, or by your replacement `load_key` in `src/keys.blood`. It is held in memory, never sent to a provider and never shown on the page.
- **Provider keys**: the config holds only the name of an environment variable, never the key. The key is read at startup and sent only to that provider as its `Authorization` header. It is never returned to callers or printed.
- **Prompts and replies**: forwarded unchanged to the provider you selected (only the top-level model name is replaced for OpenAI-native providers). The gateway does not save or log request bodies, prompts or replies. The provider receives them and may log or keep them under its own privacy policy; any local CLI or desktop client you use may keep its own logs and session files.
- **Model lists**: a provider's model list is cached for up to 24 hours at `~/.cache/llmclirouter/<provider>.json` (or `$XDG_CACHE_HOME/llmclirouter/<provider>.json`). The file holds the provider's base URL, a timestamp and model names, nothing else.
- **Config**: `~/.config/llmclirouter/config.yaml` (or the path you pass, else `./config.yaml`) holds provider names, base URLs, model names and environment variable names. No secrets are stored there.
- **Connect page**: the page at `/` is static and loads no external scripts, fonts or trackers.

## Network

By default the gateway listens on loopback (`127.0.0.1`) only. With `network: true` it binds all interfaces, so anyone who can reach the port and knows the caller key can use your providers. The gateway serves plain HTTP; put HTTPS in front before using it beyond a trusted network.

Startup status lines are printed to stderr. They list provider and model counts and configuration notes, not request bodies or prompts.
