---
name: code-review-checklist
description: Structured self-review checklist for diffs, tests, and release readiness.
---

# Code Review Checklist

Before opening a pull request or tagging a release:
1. Inspect `git diff` line by line for accidental formatting churn, leftover debug prints, or hardcoded paths.
2. Confirm every new branch or bug fix has a focused automated test.
3. Verify documentation and CLI help text match actual behavior.
4. Confirm no secrets, local paths, or machine-specific settings are staged.
