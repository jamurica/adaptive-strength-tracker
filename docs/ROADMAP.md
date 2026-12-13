# Roadmap

| Release | Deliverables and dependencies | Exit evidence |
| --- | --- | --- |
| Phase 0 | Repo/runtime audit, shared docs and contracts, Python and Node scaffolds, SQLite and Alembic, test setup | Reproducible installation, initial migration and documented handoff |
| V0.1 · Workout Tracker | Catalog, administration, alias and review queue, equipment, draft and completed training, history, editing, copy, CSV, dashboard | Real SQLite lifecycle across restart, input validation, safe merges and CSV round trips, passing desktop and mobile-width E2E |
| V0.1.1 · Data model corrections | Exercise discomfort, muscle vocabulary and Exercise–Muscle matrix with migrated V0.1 labels, body measurements with a matching policy, RIR in 0.5 steps, AST CSV v2 | Migration upgrade/downgrade/upgrade on V0.1 data, unmapped labels reported, v1 and v2 import tested |
| V0.2a · Personal records and strength estimation | Pure analytics package, comparability key, Epley/Brzycki raw and RIR-adjusted e1RM with a versioned model config, bodyweight effective load via body measurements, records with windows, ties and improvements, body-mass-only improvements marked, read-only API, a per-exercise Records table and a separate body-measurement CSV. No charts. Depends on V0.1.1. | Required 80×9 / 95×8 / 100×1 regression, missing and half-step RIR, convention and equipment separation, edit/delete recomputation, bodyweight with and without measurement, assisted machine, failed max attempt |
| V0.2b · Training analytics views | Charts, accessible SVG muscle map from the stored `view` field, volume per muscle, period comparison, optional cache if measurements show the need | Separate observed and estimated displays, documented heuristics and accessible chart text |
| V0.3 · Adaptive Progression | Fixed plans, double progression, conservative autoregulation, warm-ups, explanations and outcomes. Uses V0.2 comparable strength estimates and holds progression on recorded exercise discomfort. | Deterministic scenario tests, bounded available-load selection and traceable acceptance, modification or rejection |
| V0.4 · Goal Forecasting | Goal definition, measurability, naive and trend forecasts, stagnation, effectiveness and adaptive schedule | Walk-forward baseline comparisons, evidence gates and useful output with sparse or inconsistent data |
| V0.5 · Intelligent Training Planning | Estimated fatigue, readiness, deload, exercise substitution, adaptive plan optimization and profiles | Documented sensitivity, plausible stability across sessions and verified constraint satisfaction |
| V0.6 · Application Polish and PWA | Installable online PWA, security, authenticated owner-scoped API and administration, backups, deployment and broader E2E | Auth/ownership and restore tests, deployment review and cross-device verification |
| V1.0 · Personalized Training System | Regularized personal models, model comparison (including the Epley n = 1 convention kept in `ast-strength-v1`, DECISIONS 029), advanced analytics and separate optional LLM integration | Walk-forward validation against simpler baselines and documented applicability and failure modes |

## Out of scope until V0.2b or later

Charts, the SVG muscle map, volume analysis and period comparison, a full free-exercise-db import (license and image provenance review first, see [SOURCES.md](SOURCES.md)), phone and LAN access, authentication and recommendations (V0.3). The current release stays loopback-only.

## Next step

V0.1.1 and V0.2a are implemented, independently reviewed, and the accepted review findings are fixed and verified (see [PROJECT_STATUS.md](PROJECT_STATUS.md) and [HANDOFF.md](HANDOFF.md)). The user decides whether to merge `feat/v0.1.1-v0.2a` into `main`. Then V0.2b. Start with a design note for the charts and the accessible muscle-map contract, with sources for chart conventions. Then build an e1RM-over-time chart from `GET /exercises/{id}/strength`, keeping measured and estimated values visually distinct, before adding muscle volume.
