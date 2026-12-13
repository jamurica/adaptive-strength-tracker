# Sources and provenance

## Catalog and interface assets

- AST ships an original local starter exercise catalog with common English names, descriptive muscle tags and aliases. The seed records its provenance. Fixtures and Playwright sessions are synthetic. Interface icons are supplied by the installed Lucide package under its upstream license. [Lucide license](https://github.com/lucide-icons/lucide/blob/main/LICENSE)
- Free Exercise DB publishes exercise JSON and referenced image paths with a repository Unlicense. Review the pinned data snapshot, duplicate names, schema and individual image provenance before redistribution. AST includes no assets or exercise records from that source. [Dataset](https://github.com/yuhonas/free-exercise-db) · [Repository license](https://github.com/yuhonas/free-exercise-db/blob/main/LICENSE.md)

## Muscle vocabulary (V0.1.1)

The AST muscle vocabulary in migration 0002 is an original list of 21 English names. AST used the free-exercise-db muscle list only to align names. No records, descriptions or images were copied. Findings from a review of the repository on 2026-12-13:

- License: the repository is published under the Unlicense, a public-domain dedication. Its README says the data was restructured from wrkout/exercises.json, credited to Ollie Jennings, and states no separate upstream license. Confirm upstream terms before any bulk import.
- Muscle enum: 17 values (`abdominals`, `abductors`, `adductors`, `biceps`, `calves`, `chest`, `forearms`, `glutes`, `hamstrings`, `lats`, `lower back`, `middle back`, `neck`, `quadriceps`, `shoulders`, `traps`, `triceps`).
- Quality notes for a future import: 25 duplicate image files, no image-specific terms, and incomplete (nullable) `force`, `mechanic` and `equipment` fields.

| free-exercise-db | AST vocabulary |
| --- | --- |
| `chest` | `pectorals` |
| `shoulders` | Ambiguous: `anterior_deltoids`, `lateral_deltoids` or `posterior_deltoids`. Migration 0002 never maps it automatically. |
| `middle back` | `upper_back` |
| `lower back` | `spinal_erectors` |
| `traps` | `trapezius` |
| Other 12 values | Same slug |
| (none) | AST adds `rotator_cuff` and `hip_flexors`. |

A full free-exercise-db import is out of scope until V0.2b or later (see [ROADMAP.md](ROADMAP.md)).
- wger documents a public exercise API with filters and pagination. It lists separate terms for application code and data, with Creative Commons terms attached to individual entries. Inspect per-entry metadata and translations and separately confirm each image's author and terms before import. [wger source and licensing](https://github.com/wger-project/wger#license) · [API documentation](https://github.com/wger-project/docs/blob/master/docs/api/api.rst)

## Candidate experimental sources

- STMr is an R package for load–repetitions relationships and prescription models. Review its included example data, variable support and applicable terms before using any dataset. AST cites the package as methodology context and bundles no STMr content. [STMr repository](https://github.com/mladenjovanovic/STMr)
- OpenPowerlifting distributes bulk competition results under a public-domain dedication. Competition performance and body mass can inform descriptive reference comparisons. Evaluate rules, equipment, event populations and coverage before using the data. A meet result does not supply longitudinal set, RIR or recovery labels. [Data service](https://data.openpowerlifting.org/) · [Data terms](https://old.openpowerlifting.org/data.html)
- Personal history stays private and can support within-user validation subject to observation quality. Generated histories must carry a synthetic label, generator version, seed and scenario.

## Literature and implementation

- Matt Brzycki (1993), *Strength Testing—Predicting a One-Rep Max from Reps-to-Fatigue*. Baseline equation context. [Original paper](https://doi.org/10.1080/07303084.1993.10606684)
- Michael C. Zourdos and colleagues (2016), *Novel Resistance Training–Specific Rating of Perceived Exertion Scale Measuring Repetitions in Reserve*. Context for self-reported RIR. [Original paper](https://doi.org/10.1519/JSC.0000000000001049)
- Inspect runtime and compatibility constraints through the project manifests and installed test results. [FastAPI testing](https://fastapi.tiangolo.com/tutorial/testing/) · [SQLAlchemy SQLite dialect](https://docs.sqlalchemy.org/en/20/dialects/sqlite.html) · [Vite runtime requirements](https://vite.dev/guide/) · [Tailwind Vite integration](https://tailwindcss.com/docs/installation/using-vite)
