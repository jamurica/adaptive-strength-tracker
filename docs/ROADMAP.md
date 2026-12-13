# Roadmap

| Release | Deliverables and dependencies | Exit evidence |
| --- | --- | --- |
| Phase 0 | Repo/runtime audit, shared docs and contracts, Python and Node scaffolds, SQLite and Alembic, test setup | Reproducible installation, initial migration and documented handoff |
| V0.1 · Workout Tracker | Catalog, administration, alias and review queue, equipment, draft and completed training, history, editing, copy, CSV, dashboard | Real SQLite lifecycle across restart, input validation, safe merges and CSV round trips, passing desktop and mobile-width E2E |
| V0.1.1 · Data model corrections | Exercise discomfort, muscle vocabulary and Exercise–Muscle matrix with migrated V0.1 labels, body measurements with a matching policy, RIR in 0.5 steps, AST CSV v2 | Migration upgrade/downgrade/upgrade on V0.1 data, unmapped labels reported, v1 and v2 import tested |
| V0.2a · Personal records and strength estimation | Pure analytics package, comparability key, Epley/Brzycki raw and RIR-adjusted e1RM with a versioned model config, bodyweight effective load via body measurements, records with windows, ties and improvements, read-only API and a per-exercise Records table. No charts. Depends on V0.1.1. | Required 80×9 / 95×8 / 100×1 regression, missing and half-step RIR, convention and equipment separation, edit/delete recomputation, bodyweight with and without measurement, assisted machine, failed max attempt |
| V0.2b · Training analytics views | Charts, accessible SVG muscle map from the stored `view` field, volume per muscle, period comparison, optional cache if measurements show the need | Separate observed and estimated displays, documented heuristics and accessible chart text |
| V0.3 · Adaptive Progression | Fixed plans, double progression, conservative autoregulation, warm-ups, explanations and outcomes. Uses V0.2 comparable strength estimates and holds progression on recorded exercise discomfort. | Deterministic scenario tests, bounded available-load selection and traceable acceptance, modification or rejection |
| V0.4 · Goal Forecasting | Goal definition, measurability, naive and trend forecasts, stagnation, effectiveness and adaptive schedule | Walk-forward baseline comparisons, evidence gates and useful output with sparse or inconsistent data |
| V0.5 · Intelligent Training Planning | Estimated fatigue, readiness, deload, exercise substitution, adaptive plan optimization and profiles | Documented sensitivity, plausible stability across sessions and verified constraint satisfaction |
| V0.6 · Application Polish and PWA | Installable online PWA, security, authenticated owner-scoped API and administration, backups, deployment and broader E2E | Auth/ownership and restore tests, deployment review and cross-device verification |
| V1.0 · Personalized Training System | Regularized personal models, model comparison, advanced analytics and separate optional LLM integration | Walk-forward validation against simpler baselines and documented applicability and failure modes |

## Out of scope until V0.2b or later

Charts, the SVG muscle map, volume analysis and period comparison, a full free-exercise-db import (license and image provenance review first, see [SOURCES.md](SOURCES.md)), phone and LAN access, authentication and recommendations (V0.3). The current release stays loopback-only.

## Next step

V0.1.1 and V0.2a are implemented and pass all automated checks (see [PROJECT_STATUS.md](PROJECT_STATUS.md)). The independent V0.2a review is still outstanding. Run it first, using the checklist in [HANDOFF.md](HANDOFF.md). Then V0.2b. Start with a design note for the charts and the accessible muscle-map contract, with sources for chart conventions. Then build an e1RM-over-time chart from `GET /exercises/{id}/strength`, keeping measured and estimated values visually distinct, before adding muscle volume.
