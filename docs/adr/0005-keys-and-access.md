# 0005. One shared key, and key loading in one place

- Status: replaced by [0009](0009-no-keys-loopback-trust.md)
- Date: 2027-01-01

## Context
The owner wants one fixed key for now, does not want a dependency on `sec`, and will write their own key loading.

## Decision
All callers share one key. Every secret is read by `load_key` in `src/keys.blood`, which reads environment variables until it is replaced. The config file holds key names, never keys. The gateway listens on this machine only, unless `network` is true.

## Consequences
- Changing how keys are loaded touches one function.
- Nobody can be cut off alone: changing the key changes it for everyone.
- There is no spending limit, so per-person keys and limits must come before any public address.
