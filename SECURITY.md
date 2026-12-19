# Security policy

## Supported versions

Security fixes go into the latest release.

## Reporting a vulnerability

Please **do not open a public issue**. Use GitHub's private reporting instead: **Security → Report a vulnerability** on this repository ([direct link](https://github.com/smailsw/slimagent/security/advisories/new)).

Include a description, a minimal reproduction and the impact. You can expect an acknowledgement within 7 days.

## Scope notes

- SlimAgent itself makes no network calls and has no dependencies. The scripts in `benchmarks/` and `examples/` call the Gemini and OpenAI APIs with keys you provide through environment variables or a git-ignored `.env`.
- Data you `pack()` is sent to whichever model you choose. SlimAgent strips identifiers like UUIDs from the prompt, but it is **not** a redaction or privacy tool: names, emails and other fields are passed through.
