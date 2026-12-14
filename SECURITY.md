# Security Policy

## Scope & Design Guarantees
`agent-sync` is a local developer tool that syncs plain-text Markdown rules and local skill directories. By design:
- It makes **zero network requests**.
- It refuses symlinks and path escapes when scanning source `skills/` directories.
- It never reads, logs, or modifies client credential files, API keys, `.env` files, or MCP server configs.

## Reporting a Vulnerability
If you discover a path traversal bug, unexpected file overwrite, symlink bypass, or backup failure:
1. Please avoid posting exploit details publicly until a fix is ready.
2. Open a [GitHub Security Advisory](https://github.com/ming35753-g/agent-sync/security/advisories) or contact the maintainer via GitHub.
3. Include reproduction steps, OS/Python version, and affected command flags.
