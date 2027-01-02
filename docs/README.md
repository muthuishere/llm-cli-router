# Documentation

Start with the [README](../README.md) for what the project is and how to build and run it.

| Document | What it covers |
|---|---|
| [README.md](../README.md) | Overview, status, quick start, background service, config summary, endpoints, tests, limits |
| [docs/clients/README.md](clients/README.md) | Client configuration guides: [OpenCode](clients/opencode.md), [Karya](clients/karya.md), [Pi](clients/pi.md), [T3 Code](clients/t3code.md) |
| [SPEC.md](../SPEC.md) | The behaviour contract: decisions, endpoints, rules, config fields, acceptance checks |
| [HANDOVER.md](../HANDOVER.md) | Current state: what was tested, what is untested, files, next steps |
| [CONTRIBUTING.md](../CONTRIBUTING.md) | Setup, build/test commands, adding providers or routes, ADR/SPEC expectations, style |
| [TERMS.md](../TERMS.md) | Terms of use, provider-account risk (including Claude/Anthropic), no warranty |
| [PRIVACY.md](../PRIVACY.md) | What the gateway handles and stores, network binding, model cache |
| [docs/adr/README.md](adr/README.md) | Index of architecture decisions (ADR 0001–0008) |

## Notes

- The ADRs explain *why* a decision was made; [SPEC.md](../SPEC.md) is the current *what*. Where they differ, SPEC describes today's behaviour and an accepted ADR may describe where it is going.
- [ADR 0008](adr/0008-native-cli-providers.md) (native CLI providers inside the router, written in Blood) is accepted but not implemented yet. Today the local CLI clients run as external Node `--serve` sidecars.
- Acceptance tests are described in [SPEC.md](../SPEC.md#acceptance-checks) and the commands are in [CONTRIBUTING.md](../CONTRIBUTING.md).
