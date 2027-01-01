# 0010. Public repository and GitHub Pages

- Status: accepted
- Date: 2027-01-02
- Amends 0009: the source repository and documentation are public; the gateway itself is still loopback-only.

## Context
The owner wants the source public and the docs on GitHub Pages. Earlier ADRs gated publishing the repo on HTTPS, per-person keys and spending limits because they assumed publishing also meant hosting the gateway for callers. It does not: the repository ships a local executable and docs; each user runs it on their own machine with their own CLI logins.

## Decision
- `github.com/muthuishere/llm-cli-router` is public source, MIT licensed.
- The documentation site is GitHub Pages from `/docs` on `main`: `https://muthuishere.github.io/llm-cli-router/`.
- No public gateway is hosted. `llm-cli-router` still binds `127.0.0.1` unless the operator sets `network: true`; a public endpoint still needs a new ADR with HTTPS, per-person keys and spending limits.
- Requesting/README disclose the subscription-routing risk and point to `TERMS.md` and `PRIVACY.md`.
- The release workflow keeps publishing the darwin-arm64 binary on GitHub releases and (after the one-time npm onboarding) the npm package via OIDC trusted publishing. No npm token or other credential is stored in the repo.
- `deploy.sh` is the single entry point for the repeatable checks, build, release, Pages and npm-onboarding steps.

## Consequences
- Anyone can read, build and audit the router, and report issues.
- The repo history must stay free of credentials and local paths/secrets; tests use fake credentials and stub upstreams.
- Users still need their own local CLI logins; the project supplies no credentials and no hosted service.
