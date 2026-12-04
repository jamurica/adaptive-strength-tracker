# Adaptive Strength Tracker

- Read [PROJECT_STATUS.md](docs/PROJECT_STATUS.md) and [HANDOFF.md](docs/HANDOFF.md) before changing code. Use [PROJECT_SPEC.md](docs/PROJECT_SPEC.md), [ARCHITECTURE.md](docs/ARCHITECTURE.md) and [ROADMAP.md](docs/ROADMAP.md) for scope and contracts.
- Inspect the worktree and preserve other contributors' changes. Keep source, technical documentation and UI strings in English. Centralize user-facing copy for localization.
- Update status and handoff before a substantial task and after each logical stage. Record commands, observed outcomes, unresolved issues and the next executable step. Use VERIFIED only for checks actually run.
- Use migrations for schema changes. Preserve recorded loads, original exercise names, nullable RIR and stable workout identities. Keep workout and catalog mutations transactional.
- Keep personal data, databases, exports, secrets and local runtimes out of Git. Use only labeled synthetic history in fixtures. Review licenses and provenance before importing datasets or assets.
- Build and test the current roadmap release before implementing the next one. Keep this release loopback-only and obtain explicit authorization before publishing, pushing or deploying.
- Follow [AGENT_WORKFLOW.md](docs/AGENT_WORKFLOW.md) when dividing work. Assign exclusive file ownership for concurrent changes, review at integration and record agent tasks and outcomes in the handoff.
