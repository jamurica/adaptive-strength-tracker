# Sources and provenance

## Catalog and interface assets

- AST ships an original local starter exercise catalog with common English names, descriptive muscle tags and aliases. The seed records its provenance. The catalog has 121 exercises, all authored for AST: the first 30 since V0.1, 26 more added on 2026-12-21 from a list the user wrote for AST (presses, flies, pulldowns, rows, a shrug, curls, triceps extensions and a leg raise), Dumbbell Standing Calf Raise on 2026-12-24, three exercises for the obliques on 2026-12-25, and 61 common exercises of ordinary gyms with version 2 of the catalog on 2026-12-27 ([larger-catalog.md](plans/larger-catalog.md)). Their choice, muscles, short descriptions and Polish names were written for AST from general knowledge of the exercises; no text, list or picture was copied. Where the obliques are assigned follows the common description of each exercise, not a dataset or a measurement. No third-party dataset was used. Each exercise's ID is derived from its slug, so slugs never change. Fixtures and Playwright sessions are synthetic. Interface icons are supplied by the installed Lucide package under its upstream license. [Lucide license](https://github.com/lucide-icons/lucide/blob/main/LICENSE)
- Free Exercise DB publishes exercise JSON and referenced image paths with a repository Unlicense. Review the pinned data snapshot, duplicate names, schema and individual image provenance before redistribution. AST includes no assets or exercise records from that source. [Dataset](https://github.com/yuhonas/free-exercise-db) · [Repository license](https://github.com/yuhonas/free-exercise-db/blob/main/LICENSE.md)

## Chart library (V0.2b)

Recharts 3.11.3 was added with `npm install recharts@^3` on 2026-12-15 (DECISIONS 038). The licenses below were read from each installed package's `package.json`. All are permissive and need only the copyright notice and license text to be kept with redistributed copies, which the npm packages carry. [Recharts license](https://github.com/recharts/recharts/blob/main/LICENSE)

| License | Packages |
| --- | --- |
| MIT | recharts, @reduxjs/toolkit, redux, react-redux, redux-thunk, reselect, immer, es-toolkit, eventemitter3, decimal.js-light, tiny-invariant, react-is, use-sync-external-store, @standard-schema/utils, @standard-schema/spec (1.1.0, a runtime dependency of @reduxjs/toolkit), @types/use-sync-external-store, @types/d3-array, @types/d3-color, @types/d3-ease, @types/d3-interpolate, @types/d3-path, @types/d3-scale, @types/d3-shape, @types/d3-time, @types/d3-timer |
| ISC | d3-array, d3-color, d3-format, d3-interpolate, d3-path, d3-scale, d3-shape, d3-time, d3-time-format, d3-timer, internmap |
| BSD-3-Clause | d3-ease |
| MIT AND ISC AND BSD-3-Clause | victory-vendor (bundled d3 modules) |

Chart accessibility follows WCAG 2.2 success criterion 1.4.1, Use of Color: color is never the only means of telling measured from estimated values or one series from another. [WCAG 1.4.1](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)

## Muscle map figure (V0.2c)

The figure in `frontend/src/body-shapes.ts` is an original AST drawing, written by hand as SVG paths on 2026-12-20 (by Claude, approved by the user). No third-party drawing, anatomy atlas, icon set or component was copied or traced, so no external license applies. The region for the obliques was added the same way on 2026-12-25. It is deliberately schematic: 16 regions, not individual muscles, and not an anatomical reference. The level colors were chosen for AST and checked for color-vision deficiencies and contrast. As for the charts, color is never the only channel (WCAG 1.4.1).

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
| (none) | AST adds `rotator_cuff` and `hip_flexors`, and since migration 0008 `obliques`. |

A full free-exercise-db import is out of scope until V0.2b or later (see [ROADMAP.md](ROADMAP.md)).
- wger documents a public exercise API with filters and pagination. It lists separate terms for application code and data, with Creative Commons terms attached to individual entries. Inspect per-entry metadata and translations and separately confirm each image's author and terms before import. [wger source and licensing](https://github.com/wger-project/wger#license) · [API documentation](https://github.com/wger-project/docs/blob/master/docs/api/api.rst)

## Competition results (research only)

The [OpenPowerlifting study](../research/openpowerlifting.md) uses data from the OpenPowerlifting project, https://www.openpowerlifting.org. You may download a copy of the data at https://data.openpowerlifting.org. The project contributes its competition data to the public domain; attribution is asked for, not required, and the sentence above is its sample text ([terms](https://openpowerlifting.gitlab.io/opl-csv/introduction.html), read on 2026-12-30, and `LICENSE.txt` in the archive). Version 2026-12-26, revision `a3d94123`. The file is not in this repository and the program does not use it; the repository has only code and aggregates of at least 50 people.

## Training profiles (V0.5b)

The values of the profiles are heuristics (DECISIONS 089). These sources give a direction and an order of size, mostly from young adults and from groups, not from the person who trains. Where the step from a source to a value is a judgment, it is said.

| Value | Source | What AST takes from it |
| --- | --- | --- |
| Strength: 3–6 repetitions in the bench press, squat and deadlift, 5–8 in other compound lifts with free weights | Schoenfeld and colleagues (2021), a review of the repetition continuum: heavy loads favor maximal strength. [Sports 9(2):32](https://doi.org/10.3390/sports9020032) | The direction. The exact ranges, and that only compound lifts get them, are judgment |
| Strength: 4 sets | Rhea and colleagues (2003), a meta-analysis: in trained people the largest effect at about 80% of 1RM and four sets per muscle group. [Med Sci Sports Exerc 35(3):456–464](https://doi.org/10.1249/01.MSS.0000053727.63505.D4) | Four sets per exercise, which is a simplification: the source counts per muscle group. The methods of this meta-analysis were criticized later |
| Strength: map limits 5 and 10 | Ralston and colleagues (2017), a meta-analysis with weekly sets per exercise in three groups: at most 5, 5–9, and 10 or more, with a small advantage of more. [Sports Med 47(12):2585–2601](https://doi.org/10.1007/s40279-017-0762-7) | The limits of the groups. AST counts weighted sets of a region, not of an exercise, so they are an approximation |
| Hypertrophy: wider and higher ranges | Schoenfeld and colleagues (2021), as above: muscles grow over a wide range of loads | That the range can be chosen for practical reasons. 8–12 and 10–15 are judgment: the smallest step of a light load is then a smaller jump |
| Hypertrophy: map limits 12 and 20 | Baz-Valle and colleagues (2022), a systematic review: 12–20 weekly sets per muscle as a recommendation for young trained men, from few studies. [J Hum Kinet 81:199–210](https://doi.org/10.2478/hukin-2022-0017) | Both limits |
| Maintenance: the same ranges, 2 sets | Spiering and colleagues (2021), a review: strength was kept for up to 32 weeks with one session a week and one set per exercise when the load stayed; older adults needed more. [J Strength Cond Res 35(5):1449–1458](https://pubmed.ncbi.nlm.nih.gov/33629972/) | That the load stays and the sets go down. Two sets, not one, is a cautious choice |
| Maintenance: map limits 3 and 9 | Bickel, Cross and Bamman (2011): a third and a ninth of the earlier volume over 32 weeks; young adults kept their muscle size, older adults did not, and strength was largely kept. [Med Sci Sports Exerc 43(7):1177–1187](https://doi.org/10.1249/MSS.0b013e318207c15d) | A third and a ninth of 27 weekly sets for the thighs. The number 27 comes from reports about the study, not from its abstract |
| Strength and Hypertrophy: a load worked out again rises by at most 5% or one step | American College of Sports Medicine (2009), position stand on progression: 2–10% more load when one or two repetitions above the goal are possible. [Med Sci Sports Exerc 41(3):687–708](https://doi.org/10.1249/MSS.0b013e3181915670) | The order of size. 5%, and one step where a step is larger, are judgment. The stand has been updated since; AST takes only this number from it |
| The press behind the neck has no heavy range in any profile | None | A choice of caution by the user (DECISIONS 090), not a finding about the exercise |
| Region weights | None | Judgment. Strength favors the regions that the big lifts train directly; Hypertrophy counts the small regions half instead of a quarter |

## Careful start of an own plan

For the study in the [plan of own training plans](plans/own-plan.md#2-study-of-the-careful-start). The careful start is not implemented (DECISIONS 093), so no factor of this table is used by AST. Only the study by Wong and colleagues was read in full; the others were read as abstracts.

| Source | What it says | What the study took from it |
| --- | --- | --- |
| Saeterbakken, van den Tillaar and Fimland (2011), chest press with a barbell, dumbbells and a Smith machine. [Abstract](https://www.semanticscholar.org/paper/6baff2f6f89f8d4ac73b7ef95eff820d9c56721d) | The dumbbell 1RM was 17% below the barbell | The factor 0.83 from a barbell to dumbbells. Using it for other exercises than the bench press is judgment |
| Saeterbakken and Fimland (2013), shoulder presses. [J Strength Cond Res 27(7):1824–1831](https://doi.org/10.1519/JSC.0b013e318276b873) | Standing dumbbell press about 7% below the standing barbell press | That dumbbells are lighter here too. The larger reduction is kept, which is the careful side |
| Wong, Ngo, Tse and Smith (2013), 6RM of other exercises from the bench press. [J Sports Sci Med 12(1):38–43](https://pmc.ncbi.nlm.nih.gov/articles/PMC3761768/) | Mean errors of 6.5–8.5% in the 29 active men from whom the formulas were made | That a group formula has errors of this size even in its own data. No formula is used |
| Ebben and colleagues (2008), leg exercises from the squat. J Strength Cond Res 22(6):1947–1949 | Standard errors of about 10–13 kg | That such estimates are wide. No formula is used |

## A lighter week

The user switches it on and AST does what it is told (DECISIONS 105). These sources say how such weeks are done, not how much is best. Only their abstracts were read (2026-12-27).

| Source | What it says | What AST takes from it |
| --- | --- | --- |
| Rogerson and colleagues (2024), a survey of 246 strength and physique athletes. [Sports Med Open](https://pmc.ncbi.nlm.nih.gov/articles/PMC10948666) | All of them have such weeks, mostly to manage fatigue, and mostly with the same exercises | The same exercises |
| Bell and colleagues (2023), a Delphi study with coaches. [Sports Med Open](https://pmc.ncbi.nlm.nih.gov/articles/PMC10511399/) | Coaches lower the volume by fewer repetitions in a set, fewer sets, or both | Fewer sets |
| Coleman and colleagues (2024), a controlled trial with 39 people. [PeerJ](https://peerj.com/articles/16777) | One week without any training in the middle of nine weeks: less gain of strength in the legs, no difference in muscle growth | That AST promises no effect. It was a week without training, not a lighter one |
| 90% of the load, 60% of the sets, RIR 4 | None | Judgment. The user can change the first two |

## Candidate experimental sources

- STMr is an R package for load–repetitions relationships and prescription models. Review its included example data, variable support and applicable terms before using any dataset. AST cites the package as methodology context and bundles no STMr content. [STMr repository](https://github.com/mladenjovanovic/STMr)
- OpenPowerlifting distributes bulk competition results under a public-domain dedication. Competition performance and body mass can inform descriptive reference comparisons. Evaluate rules, equipment, event populations and coverage before using the data. A meet result does not supply longitudinal set, RIR or recovery labels. [Data service](https://data.openpowerlifting.org/) · [Data terms](https://old.openpowerlifting.org/data.html)
- Personal history stays private and can support within-user validation subject to observation quality. Generated histories must carry a synthetic label, generator version, seed and scenario.

## Literature and implementation

- Matt Brzycki (1993), *Strength Testing—Predicting a One-Rep Max from Reps-to-Fatigue*. Baseline equation context. [Original paper](https://doi.org/10.1080/07303084.1993.10606684)
- Michael C. Zourdos and colleagues (2016), *Novel Resistance Training–Specific Rating of Perceived Exertion Scale Measuring Repetitions in Reserve*. Context for self-reported RIR. [Original paper](https://doi.org/10.1519/JSC.0000000000001049)
- Inspect runtime and compatibility constraints through the project manifests and installed test results. [FastAPI testing](https://fastapi.tiangolo.com/tutorial/testing/) · [SQLAlchemy SQLite dialect](https://docs.sqlalchemy.org/en/20/dialects/sqlite.html) · [Vite runtime requirements](https://vite.dev/guide/) · [Tailwind Vite integration](https://tailwindcss.com/docs/installation/using-vite)
