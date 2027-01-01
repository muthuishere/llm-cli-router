# 0003. Pass requests through, do not rebuild them

- Status: accepted; for OpenAI-native providers. Native CLI provider kinds translate instead (amended by 0008)
- Date: 2027-01-01

## Context
Providers add fields all the time: tools, images, reasoning settings, JSON mode. A gateway that parses a request into its own types and writes it out again drops whatever it does not know.

## Decision
For OpenAI-native providers, find the top-level `model` value, replace only those bytes, and forward the rest exactly as sent. Return the provider's status and body unchanged, and stream it as it arrives. Native CLI providers are translated to and from OpenAI's shape (ADR 0008).

## Consequences
- Tool calling and future options work without a change here.
- Differences between providers stay visible to the caller.
- A body with no model, two models or a model that is not text is refused, because there is no single safe edit.
