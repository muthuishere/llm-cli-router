# 0007. One config file, excludes, and a day-long model cache

- Status: accepted; amended by 0008/0009 (provider kinds, no keys)
- Date: 2027-01-01

## Context
The owner wants one config file at `~/.config/llmclirouter/config.yaml` that already
lists every provider and model, so leaving one out is an edit to an exclude list, not
writing a provider from scratch. Providers that serve `/v1/models` (the local CLI
clients, OpenRouter) need not be asked on every start.

## Decision
- With no argument the gateway reads `~/.config/llmclirouter/config.yaml`, else
  `./config.yaml`. YAML and JSON are both accepted (same fields).
- `exclude.providers` drops providers entirely. `exclude.models` drops a
  `provider/model` pair, or a bare model name from every provider. Excluded entries
  are logged and are not listed or routed.
- A provider's own `models` list, when present, is used as written. Otherwise the list
  is read from the provider's own catalogue (`GET {base_url}/models` for an
  OpenAI-compatible entry), stripped of the provider's own prefix
  (`opencode-go/...` becomes `...`; OpenRouter's `vendor/model` ids are kept), and
  cached for 24 hours in `~/.cache/llmclirouter/<provider>.json`
  (`$XDG_CACHE_HOME` if set). A fresh cache is used without a network call; if the live
  read fails, a stale cache is used with a note.
- The cache holds only model names, a base URL and a timestamp. No keys.

## Consequences
- Editing excludes is the normal way to change what the catalog offers.
- A model added upstream appears within a day (or at once with `models` in the config).
- Deleting the cache directory forces a fresh read.
- The cache is not shared between providers with the same name and a different
  `base_url`; a changed `base_url` is treated as a cache miss.
