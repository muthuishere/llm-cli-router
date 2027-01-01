# 0006. Providers and models in the catalog

- Status: accepted; amended by 0008 and 0009 (no caller key, no `api_key_env`)
- Date: 2027-01-01

## Context
Callers need to see which providers are ready and which models each one offers,
and which providers offer the same model (`grok-4.7` is on both `grok` and
`opencode`). OpenRouter does this with a models list and a per-model endpoints
list. Local clients add a second case: a provider that needs no key at all.

## Decision
- The model id stays `provider/model` (ADR 0004).
- Add three read-only endpoints, under `/v1` and `/api/v1`, needing no key (ADR 0009):
  - `GET /providers` - every configured provider, `available` and `model_count`.
  - `GET /models/providers` - each bare model name with every provider that lists it.
  - `GET /models/{provider}/{model}/endpoints` - OpenRouter's shape
    `{data:{id,name,endpoints:[{provider_name,tag,model_id,status}]}}`.
- A provider with a local CLI login (or a local OpenAI-compatible server with no key)
  is ready with no provider API key.
- A provider whose local CLI credential cannot be found stays visible with
  `available:false`; it is not routable and its prefix counts as unknown, as in ADR 0004.
- `/v1/models` still lists only ready providers' models.

## Consequences
- The catalog says what the gateway can do; it still has no pricing, latency,
  context length or uptime.
- More callers can find a model by bare name, then pin it with `provider/model`.
- Providers cannot be added at runtime; the list is the config file at startup.
