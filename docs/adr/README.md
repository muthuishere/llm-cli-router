# Decisions

| ADR | Decision |
|---|---|
| [0001](0001-what-this-project-is.md) | What this project is, and what it is not |
| [0002](0002-written-in-blood.md) | Written in Blood |
| [0003](0003-pass-through-not-translate.md) | Pass requests through, do not rebuild them |
| [0004](0004-routing-by-model-name.md) | Route by provider/model |
| [0005](0005-keys-and-access.md) | One shared key, and key loading in one place (replaced by 0009) |
| [0006](0006-catalog-and-providers.md) | Providers and models in the catalog |
| [0007](0007-config-excludes-and-model-cache.md) | One config file, excludes, and a day-long model cache |
| [0008](0008-native-cli-providers.md) | The CLI clients live inside the router, written in Blood |
| [0009](0009-no-keys-loopback-trust.md) | No keys: loopback trust, local CLI logins only |
| [0010](0010-public-repo-and-github-pages.md) | Public repository and GitHub Pages (gateway stays loopback) |

To change a decision, add a new ADR and mark the old one as replaced.
