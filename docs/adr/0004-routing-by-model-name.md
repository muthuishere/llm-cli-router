# 0004. Route by provider/model

- Status: accepted; key-unavailable consequence amended by 0008/0009
- Date: 2027-01-01

## Context
A caller has one address, so the model name has to say where the request goes. OpenRouter already made `vendor/model` familiar.

## Decision
The part before the first slash picks the provider; the rest is that provider's model name. An unknown prefix goes to the provider named `openrouter`, when there is one. There is no automatic retry with another provider.

## Consequences
- No routing table to maintain.
- The same model can have two names, such as `anthropic/...` directly and `openrouter/anthropic/...`.
- If a provider is unavailable (its local CLI credential is missing or it was skipped), its prefix counts as unknown, so the request goes to the provider named `openrouter` if configured, otherwise it is a 404. There are no provider API keys (ADR 0009).
- If a provider is down, the caller sees the error.
