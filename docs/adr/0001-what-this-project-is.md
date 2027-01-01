# 0001. What this project is, and what it is not

- Status: accepted; amended by 0008 (native CLI providers translated inside the executable) and 0009 (no keys, loopback trust)
- Date: 2027-01-01

## Context
People want to use many AI providers without handling each one's address, key and quirks. OpenRouter solves this as a hosted service. We want a small version we run ourselves and can show others how to connect to. It is also a real test of Blood.

## Decision
**It is**
- a gateway in one executable, on one port;
- one loopback address in front of many providers, with no API key (loopback trust, ADR 0009);
- compatible with OpenAI clients: chat, responses, embeddings, models, streaming and tool calling;
- open to any provider that speaks the OpenAI API, added in a config file;
- a page that shows people how to connect.

**It is not**
- a model, or a host for models;
- a billing system, a user system or a marketplace;
- a translator for arbitrary providers that do not speak the OpenAI API; the four native local CLI kinds (Claude, Devin, OpenCode, Grok) are translated inside the gateway (ADR 0008);
- a cache, a prompt store or a content filter: it does not save or inspect what people send, beyond reading the model name;
- a replacement for HTTPS, a firewall or usage limits;
- production-hardened. Blood is pre-alpha.

## Consequences
The code stays small enough to read in one sitting. A feature on the "not" list needs a new ADR first.
