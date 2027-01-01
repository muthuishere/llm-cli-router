# 0002. Written in Blood

- Status: accepted
- Date: 2027-01-01

## Context
The gateway must be one file to copy and run, and must hold many slow streams at once. Go would be the safe choice. Blood ships HTTP, streaming proxy, worker pool and TLS packages, plus an LLM gateway example.

## Decision
Write it in Blood 0.0.30, using its `http` package and the `tls.awslc` TLS backend, starting from the structure of its `llm-gateway` example.

## Consequences
- One small executable with no runtime to install.
- Blood has no backward compatibility before 1.0, so an upgrade may need code changes.
- The bindings to AWS-LC are unaudited, and providers must support TLS 1.3.
- If Blood becomes a blocker, SPEC.md and the acceptance test describe the behaviour well enough to rewrite it in another language. The test only talks to the executable.
