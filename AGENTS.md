# Adaptive Strength Tracker

- Read [PROJECT_STATUS.md](docs/PROJECT_STATUS.md) and [HANDOFF.md](docs/HANDOFF.md) before changing code. Use [PROJECT_SPEC.md](docs/PROJECT_SPEC.md), [ARCHITECTURE.md](docs/ARCHITECTURE.md) and [ROADMAP.md](docs/ROADMAP.md) for scope and contracts.
- Inspect the worktree and preserve other contributors' changes. Keep source, technical documentation and UI strings in English. Centralize user-facing copy for localization.
- Update status and handoff before a substantial task and after each logical stage. Record commands, observed outcomes, unresolved issues and the next executable step. Use VERIFIED only for checks actually run.
- Use migrations for schema changes. Preserve recorded loads, original exercise names, nullable RIR and stable workout identities. Keep workout and catalog mutations transactional.
- Owner scoping (DECISIONS 039): every new table holding user data has a non-null `user_id` foreign key to `users`, or is a child reached only through such a table (as sets through workouts). Every query, endpoint, analytics loader, export and import that reads or writes personal data is limited to the owner, including lookups by ID. Another owner's record returns 404, never its content. Shared catalog and reference data are the only unscoped tables until V0.6 decides otherwise.
- Keep personal data, databases, exports, secrets and local runtimes out of Git. Use only labeled synthetic history in fixtures. Review licenses and provenance before importing datasets or assets.
- Build and test the current roadmap release before implementing the next one. Keep this release loopback-only and obtain explicit authorization before publishing, pushing or deploying.
- Follow [AGENT_WORKFLOW.md](docs/AGENT_WORKFLOW.md) when dividing work. Assign exclusive file ownership for concurrent changes, review at integration and record agent tasks and outcomes in the handoff.
