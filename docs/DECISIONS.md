# Decisions

| Decision | Rationale and consequence |
| --- | --- |
| 001 · Modular monolith on SQLite | Low local setup cost and a transactional write boundary across workout, catalog and transfer. SQLAlchemy and Alembic keep the PostgreSQL path open. |
| 002 · Workout aggregate with revision | One request persists a full session while retaining existing child IDs. Stale edits fail with a conflict. |
| 003 · Stable exercise registry | Exact names share normalized uniqueness. Fuzzy search provides candidates. Provisional names support immediate logging and explicit human resolution. |
| 004 · Recorded load semantics | Weight, RIR, attempt status and failure are distinct observations. Store loading convention and execution on the recorded exercise and keep ratio in equipment. |
| 005 · Local authored catalog | Provide a deterministic, idempotent seed with documented provenance and licensing checks before third-party datasets or images are imported. |
| 006 · CSV v1 identity transfer | Stable workout IDs give repeat-import safety. Strict ordered records preserve drafts and optional observations. Unknown exercise references enter review and ambiguous equipment conflicts require a user decision. |
| 007 · Local access | Vite proxy and loopback binding support the single-person phase. Public hosting requires a later authenticated release. |
| 008 · Native activity chart | Eight weekly counts only need a responsive CSS chart and accessible text. Add a dedicated chart library when analytics interactions justify it. |
| 009 · Baselines first | Record immutable inputs and transparent deterministic rules before estimating personal parameters or evaluating probabilistic forecasts. |
