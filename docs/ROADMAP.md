# Roadmap

| Release | Deliverables and dependencies | Exit evidence |
| --- | --- | --- |
| Phase 0 | Repo/runtime audit, shared docs and contracts, Python and Node scaffolds, SQLite and Alembic, test setup | Reproducible installation, initial migration and documented handoff |
| V0.1 · Workout Tracker | Catalog, administration, alias and review queue, equipment, draft and completed training, history, editing, copy, CSV, dashboard | Real SQLite lifecycle across restart, input validation, safe merges and CSV round trips, passing desktop and mobile-width E2E |
| V0.2 · Training Analytics | PR engine, Epley and Brzycki baselines, charts, Exercise–Muscle matrix and accessible SVG map, volume and period comparison. Depends on verified V0.1 records. | Auditable formulas, required 80×9 / 95×8 / 100×1 regression, history edit/delete recomputation and separate observed and estimated displays |
| V0.3 · Adaptive Progression | Fixed plans, double progression, conservative autoregulation, warm-ups, explanations and outcomes. Uses V0.2 comparable strength estimates. | Deterministic scenario tests, bounded available-load selection and traceable acceptance, modification or rejection |
| V0.4 · Goal Forecasting | Goal definition, measurability, naive and trend forecasts, stagnation, effectiveness and adaptive schedule | Walk-forward baseline comparisons, evidence gates and useful output with sparse or inconsistent data |
| V0.5 · Intelligent Training Planning | Estimated fatigue, readiness, deload, exercise substitution, adaptive plan optimization and profiles | Documented sensitivity, plausible stability across sessions and verified constraint satisfaction |
| V0.6 · Application Polish and PWA | Installable online PWA, security, authenticated owner-scoped API and administration, backups, deployment and broader E2E | Auth/ownership and restore tests, deployment review and cross-device verification |
| V1.0 · Personalized Training System | Regularized personal models, model comparison, advanced analytics and separate optional LLM integration | Walk-forward validation against simpler baselines and documented applicability and failure modes |

V0.1 closes only when README commands start both services, the migration creates the schema, mutations and persistence pass, the integrated workflow works at desktop and mobile sizes, and the known limitations and handoff reflect the tested state.

The next V0.2 implementation step after explicit authorization is a pure PR and strength-estimation package with unit tests for the specified three-set case, missing RIR, a single and incompatible load conventions. Use measured versus estimated labels before integrating analytics routes.
