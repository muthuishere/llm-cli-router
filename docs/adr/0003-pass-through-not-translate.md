# 0003. Pass requests through, do not rebuild them

- Status: accepted
- Date: 2027-01-01

## Context
Providers add fields all the time: tools, images, reasoning settings, JSON mode. A gateway that parses a request into its own types and writes it out again drops whatever it does not know.

## Decision
Find the top-level `model` value, replace only those bytes, and forward the rest exactly as sent. Return the provider's status and body unchanged, and stream it as it arrives.

## Consequences
- Tool calling and future options work without a change here.
- Differences between providers stay visible to the caller.
- A body with no model, two models or a model that is not text is refused, because there is no single safe edit.
