# Engineering & Collaboration Guidelines

## 1. Clarify Before Coding
- Check existing repository files, conventions, and tests before asking questions.
- Verify API signatures, config keys, and dependency versions from source or official docs instead of guessing.
- Ask focused clarifying questions only when ambiguity would cause major rework or cross permission boundaries.

## 2. Scoped Changes
- Keep edits to existing code surgical: modify only lines required for the task and avoid drive-by reformatting.
- Delete dead code and unused imports introduced by your change.
- Avoid speculative abstractions for requirements that do not exist yet.

## 3. Verification & Safety Guardrails
- Define how to verify a change before implementing it, and run relevant unit tests, linters, or builds afterward.
- Report only what was actually verified and explicitly call out untested areas.
- Never commit secrets, tokens, `.env` files, or private credentials. Always confirm before destructive or remote publishing actions.
