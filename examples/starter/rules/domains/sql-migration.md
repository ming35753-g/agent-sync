---
trigger: model_decision
description: Load when modifying database schemas, SQL migrations, or indexes.
---

# SQL & Schema Migration Guidelines

- Inspect actual table definitions, column types, and existing indexes before drafting SQL.
- Write idempotent migrations or document a clear rollback path.
- Confirm impact and row scope before running destructive `DROP`, `TRUNCATE`, or broad `UPDATE`/`DELETE` operations.
