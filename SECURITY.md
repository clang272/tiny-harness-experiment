# Security

This project is a prototype harness for local model tool use. Do not expose it to private data or side-effecting integrations without reviewing the tool policy and confirmation behavior for your use case.

## Reporting Issues

Please report security issues privately to the repository owner rather than opening a public issue.

## Current Safety Boundaries

- The model cannot execute arbitrary code.
- Tool calls must parse as structured JSON.
- Tool arguments are schema-validated.
- Side-effect tools can require confirmation.
- Destructive tools can be explicitly denied by policy.

These boundaries are useful for prototyping, but they are not a complete mobile app security review.
