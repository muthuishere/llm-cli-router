# 0001. What this project is, and what it is not

- Status: accepted
- Date: 2027-01-01

## Context
People want to use many AI providers without handling each one's address, key and quirks. OpenRouter solves this as a hosted service. We want a small version we run ourselves and can show others how to connect to. It is also a real test of Blood.

## Decision
**It is**
- a gateway in one executable, on one port;
- one address and one API key in front of many providers;
- compatible with OpenAI clients: chat, responses, embeddings, models, streaming and tool calling;
- open to any provider that speaks the OpenAI API, added in a config file;
- a page that shows people how to connect.

**It is not**
- a model, or a host for models;
- a billing system, a user system or a marketplace;
- a translator for providers that do not speak the OpenAI API;
- a cache, a prompt store or a content filter: it does not save or inspect what people send, beyond reading the model name;
- a replacement for HTTPS, a firewall or usage limits;
- production-hardened. Blood is pre-alpha.

## Consequences
The code stays small enough to read in one sitting. A feature on the "not" list needs a new ADR first.
