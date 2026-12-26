"""How well a first load can be estimated from similar exercises (plan ``docs/plans/own-plan.md``).

Nothing here is product code, and nothing is written to a database. For every exercise the script
hides the whole history of that exercise, estimates the load of a session only from workouts dated
before it, and compares the estimate with what the session showed. Two samples are kept apart:

- *first sessions*: the first session of each exercise, one case per exercise. This is the
  situation of a careful start, and only this sample decides.
- *every session*: the same with each later session of the exercise, whose own history stays hidden.
  The cases of one exercise depend on each other, so this sample only illustrates.

The first rule and its threshold were written before the results on any history were read. The
second rule, which the plan takes, was chosen after that look, so it still needs new first sessions
to confirm it. The report keeps the two apart.

By default the script builds the synthetic demo database in a temporary folder and writes
``research/careful-start-replay.md``. The starting strength of every demo exercise was invented by
the author of the demo, so the demo checks the procedure and says nothing about real ratios.

With ``--database`` the script opens your database read-only. That report holds your training data,
so it is written to ``.ast-local/careful-start-replay.md`` or outside the repository:

    .\\.venv\\Scripts\\python.exe research\\careful_start_replay.py --database <copy>
"""

import argparse
import importlib.util
import statistics
import sys
import tempfile
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import ModuleType

from ast_app.analytics import (
    DEFAULT_MODEL,
    DEFAULT_PROGRESSION_CONFIG,
    BodyMassSeries,
    ComparisonKey,
    SetObservation,
    resolve_rep_range,
)
from ast_app.analytics.estimation import brzycki, epley, estimate_e1rm
from ast_app.analytics.loads import at_or_easier, load_scale
from ast_app.analytics.observations import BODY_MASS_CONVENTIONS, set_load
from ast_app.analytics.progression import build_sessions
from ast_app.config import ROOT_DIR, Settings
from ast_app.domain import EquipmentType, Execution, LoadingConvention, MuscleRole
from ast_app.identity import current_user_id
from ast_app.planning import CatalogExercise


def _sibling(name: str) -> ModuleType:
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(f"{name}.py"))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


planning = _sibling("planning_replay")
base = planning.base
table = base.table

DEMO_REPORT = ROOT_DIR / "research" / "careful-start-replay.md"
PRIVATE_REPORT = ROOT_DIR / ".ast-local" / "careful-start-replay.md"

# The rule under test, fixed in advance.
#
# A similar exercise has the same movement pattern and the same mechanics, and its muscle weights
# have at least this cosine. The substitutes of ast-plan-v2 ask only for 0.5.
MIN_SIMILARITY = 0.8
# The strength of the similar exercise: the median of its last sessions, none older than this.
SOURCE_SESSIONS = 3
SOURCE_DAYS = 84
# Repetitions left in reserve at the lower end of the range, and the share taken off on top.
RESERVE_REPS = 3
MARGIN = 0.10
# From a barbell to dumbbells the load of both hands together falls: 17% in the chest press
# (Saeterbakken 2011). No factor ever raises a load, so the way back has none.
BARBELL_TO_DUMBBELL = 0.83

# The quality threshold, fixed in advance, for the first sessions of one kind of pair.
MIN_CASES = 5
MAX_MEDIAN_ERROR = 0.15
MAX_TOO_HEAVY_SHARE = 0.10
MAX_TOO_HEAVY = 0.10

# The rule that the plan takes, chosen after the first look: only between free weights with at least
# one dumbbell exercise, and the lowest estimate of all similar exercises. Two barbell lifts are left
# out: a Romanian deadlift from a deadlift is too heavy. A start that is too light costs one light set,
# so its threshold asks for a share of the careful load instead of a small error.
DESIGN_MIN_CASES = 10
DESIGN_MIN_SHARE = 0.60

FREE = (EquipmentType.BARBELL, EquipmentType.DUMBBELL)
MARGINS = (0.0, 0.10, 0.20, 0.30)
SIMILARITIES = (0.5, 0.8, 0.95)


@dataclass(frozen=True, slots=True)
class Variant:
    """An exercise as it is loaded. Devices are ignored: the exercise is what a plan names."""

    exercise_id: str
    convention: LoadingConvention
    execution: Execution

    @property
    def body_mass(self) -> bool:
        return self.convention in BODY_MASS_CONVENTIONS


@dataclass(frozen=True, slots=True)
class Point:
    """One session of a variant: the median raw e1RM of its working sets, as V0.3 reads it."""

    variant: Variant
    performed_on: date
    equipment_id: str | None
    # Both hands or both legs together, so different conventions are on one scale.
    e1rm: float
    # Effective minus recorded load, and what one recorded kilogram counts on the common scale.
    body_mass: float
    recorded_load: float | None


@dataclass(frozen=True, slots=True)
class Case:
    """An estimate for one session with the history of its exercise hidden."""

    target: Point
    source: Variant
    similarity: float
    kind: str
    direction: str
    group: str
    first: bool
    # The estimated and the shown one-repetition maximum, on the common scale.
    estimated: float
    # The start load after the reserve, the margin and the rounding, in the recorded convention.
    start_load: float
    # Loads that the session supports for the lower end of the range: with the reserve and to failure.
    careful_load: float
    hardest_load: float

    @property
    def error(self) -> float:
        """Positive when the estimate was too high."""
        return self.estimated / self.target.e1rm - 1

    @property
    def too_heavy(self) -> float:
        """How far the start load lies above the hardest load for the lower end of the range."""
        return self.start_load / self.hardest_load - 1

    @property
    def share_of_careful(self) -> float:
        return self.start_load / self.careful_load


def factor(repetitions: float) -> float:
    """The e1RM of one kilogram lifted for these repetitions, by ``ast-strength-v1``."""
    value = Decimal(str(repetitions))
    return float((epley(Decimal(1), value) + brzycki(Decimal(1), value)) / 2)


def sides(variant: Variant) -> int:
    """What one recorded kilogram counts for both sides together."""
    per_side = variant.convention in {LoadingConvention.PER_HAND, LoadingConvention.PER_SIDE}
    return 2 if per_side or variant.execution == Execution.UNILATERAL else 1


def points(
    observations: Iterable[SetObservation], body_mass: BodyMassSeries
) -> dict[Variant, list[Point]]:
    """Every session with an estimate, oldest first, per variant."""
    by_key: dict[ComparisonKey, list[SetObservation]] = defaultdict(list)
    for item in observations:
        by_key[item.key].append(item)
    found: dict[Variant, list[Point]] = defaultdict(list)
    for key, own in by_key.items():
        variant = Variant(key.exercise_id, key.loading_convention, key.execution)
        for session in build_sessions(own, date.max):
            estimates, mass = [], 0.0
            for item in session.at_load:
                load = set_load(item, body_mass)
                if load.load_kg is None or item.repetitions < 1:
                    continue
                estimate = estimate_e1rm(load.load_kg, Decimal(item.repetitions), DEFAULT_MODEL)
                if estimate is not None:
                    estimates.append(float(estimate.ensemble_kg))
                    if variant.body_mass and load.body_mass is not None:
                        mass = float(load.body_mass.body_mass_kg)
            if estimates:
                recorded = session.working_load
                found[variant].append(
                    Point(
                        variant=variant,
                        performed_on=session.performed_on,
                        equipment_id=key.equipment_id,
                        e1rm=statistics.median(estimates) * sides(variant),
                        body_mass=mass,
                        recorded_load=float(recorded) if recorded is not None else None,
                    )
                )
    return {
        variant: sorted(own, key=lambda item: (item.performed_on, item.equipment_id or ""))
        for variant, own in sorted(
            found.items(), key=lambda item: (item[0].exercise_id, item[0].convention)
        )
    }


def cosine(first: CatalogExercise, second: CatalogExercise) -> float:
    one = {share.muscle: float(share.weight) for share in first.muscles}
    two = {share.muscle: float(share.weight) for share in second.muscles}
    dot = sum(one[name] * two[name] for name in sorted(one.keys() & two.keys()))
    norms = sum(v * v for v in one.values()) * sum(v * v for v in two.values())
    return dot / norms**0.5 if norms else 0.0


def similar(first: CatalogExercise, second: CatalogExercise, minimum: float) -> float | None:
    """The similarity of two exercises that a load may be carried between, else None."""
    if first.exercise_id == second.exercise_id or first.mechanics != second.mechanics:
        return None
    if not first.movement_pattern or first.movement_pattern != second.movement_pattern:
        return None
    if not any(share.role == MuscleRole.PRIMARY for share in first.muscles):
        return None
    value = cosine(first, second)
    return value if value >= minimum - 1e-9 else None


def kind_of(source: CatalogExercise, target: CatalogExercise) -> str:
    """The kind of a pair, by the equipment types of the two exercises."""
    names = sorted((source.equipment_type.value, target.equipment_type.value))
    return "–".join(names)


def direction_of(source: CatalogExercise, target: CatalogExercise) -> str:
    return f"{source.equipment_type.value} → {target.equipment_type.value}"


def group_of(source: CatalogExercise, target: CatalogExercise) -> str:
    """The coarse groups that the design decides about."""
    types = {source.equipment_type, target.equipment_type}
    if not types <= set(FREE):
        return "with a machine or cable"
    return "with a dumbbell" if EquipmentType.DUMBBELL in types else "barbell–barbell"


def conversion(source: CatalogExercise, target: CatalogExercise) -> float:
    if (source.equipment_type, target.equipment_type) == FREE:
        return BARBELL_TO_DUMBBELL
    return 1.0


@dataclass(frozen=True, slots=True, kw_only=True)
class Rule:
    similarity: float = MIN_SIMILARITY
    margin: float = MARGIN
    converted: bool = True


def level(own: Sequence[Point], day: date) -> float | None:
    """The strength before a day: the median of the last sessions that are not too old."""
    recent = [p.e1rm for p in own if p.performed_on < day]
    recent_days = [p.performed_on for p in own if p.performed_on < day]
    if not recent or (day - recent_days[-1]).days > SOURCE_DAYS:
        return None
    return statistics.median(
        value
        for value, when in list(zip(recent, recent_days, strict=True))[-SOURCE_SESSIONS:]
        if (day - when).days <= SOURCE_DAYS
    )


@dataclass(frozen=True, slots=True)
class Data:
    series: Mapping[Variant, Sequence[Point]]
    catalog: Mapping[str, CatalogExercise]
    names: Mapping[str, str]
    ranges: Mapping[str, tuple[int, int]]


def start_load(
    data: Data, target: Point, estimated: float, rule: Rule
) -> tuple[float, float, float]:
    """The start load and the two loads that the session itself supports, as recorded."""
    variant = target.variant
    low, _ = resolve_rep_range(variant.exercise_id, data.ranges, DEFAULT_PROGRESSION_CONFIG).bounds

    def recorded(e1rm: float, repetitions: float) -> float:
        return e1rm / factor(repetitions) / sides(variant) - target.body_mass

    wanted = recorded(estimated * (1 - rule.margin), low + RESERVE_REPS)
    scale = load_scale(
        convention=variant.convention,
        exercise_type=data.catalog[variant.exercise_id].equipment_type,
        device=None,
        history_kg=(),
        config=DEFAULT_PROGRESSION_CONFIG,
    )
    chosen = at_or_easier(scale, Decimal(str(round(wanted, 6)))).load_kg
    load = float(chosen) if chosen is not None else wanted
    return load, recorded(target.e1rm, low + RESERVE_REPS), recorded(target.e1rm, low)


def cases(data: Data, rule: Rule = Rule(), *, all_sources: bool = False) -> list[Case]:
    """Every session with a similar exercise trained before it. One case each, or one per source.

    The best source is the most similar one; then one with the same equipment type, then the one
    trained most recently.
    """
    found = []
    first_day: dict[str, date] = {}
    for variant, own in data.series.items():
        day = own[0].performed_on
        first_day[variant.exercise_id] = min(first_day.get(variant.exercise_id, day), day)
    for variant, own in data.series.items():
        exercise = data.catalog.get(variant.exercise_id)
        if exercise is None or variant.convention == LoadingConvention.BODYWEIGHT:
            continue
        for target in own:
            options = []
            for other, history in data.series.items():
                source = data.catalog.get(other.exercise_id)
                if source is None or other.body_mass != variant.body_mass:
                    continue
                similarity = similar(exercise, source, rule.similarity)
                strength = level(history, target.performed_on)
                if similarity is None or strength is None:
                    continue
                last = max(p.performed_on for p in history if p.performed_on < target.performed_on)
                same = source.equipment_type == exercise.equipment_type
                options.append((similarity, same, last, other.exercise_id, other, strength))
            options.sort(key=lambda item: item[:4], reverse=True)
            for similarity, _, _, _, other, strength in options if all_sources else options[:1]:
                source = data.catalog[other.exercise_id]
                share = conversion(source, exercise) if rule.converted else 1.0
                estimated = strength * share
                load, careful, hardest = start_load(data, target, estimated, rule)
                if careful <= 0 or hardest <= 0:
                    continue
                found.append(
                    Case(
                        target=target,
                        source=other,
                        similarity=similarity,
                        kind=kind_of(source, exercise),
                        direction=direction_of(source, exercise),
                        group=group_of(source, exercise),
                        first=target.performed_on == first_day[variant.exercise_id],
                        estimated=estimated,
                        start_load=load,
                        careful_load=careful,
                        hardest_load=hardest,
                    )
                )
    return found


# Summary.


@dataclass(frozen=True, slots=True)
class Summary:
    cases: int
    exercises: int
    median_error: float
    median_absolute: float
    largest_over: float
    too_heavy: int
    largest_too_heavy: float
    share_of_careful: float

    @property
    def verdict(self) -> str:
        if self.exercises < MIN_CASES:
            return "too few cases"
        if self.median_absolute > MAX_MEDIAN_ERROR:
            return "fails: error"
        if self.too_heavy > MAX_TOO_HEAVY_SHARE * self.cases:
            return "fails: too heavy too often"
        if self.largest_too_heavy > MAX_TOO_HEAVY:
            return "fails: one start far too heavy"
        return "passes"

    @property
    def design_verdict(self) -> str:
        if self.exercises < DESIGN_MIN_CASES:
            return "too few cases"
        if self.too_heavy > MAX_TOO_HEAVY_SHARE * self.cases:
            return "fails: too heavy too often"
        if self.largest_too_heavy > MAX_TOO_HEAVY:
            return "fails: one start far too heavy"
        if self.share_of_careful < DESIGN_MIN_SHARE:
            return "fails: too light to help"
        return "passes"


def summarize(found: Sequence[Case]) -> Summary:
    errors = [item.error for item in found]
    return Summary(
        cases=len(found),
        exercises=len({item.target.variant.exercise_id for item in found}),
        median_error=statistics.median(errors),
        median_absolute=statistics.median(abs(value) for value in errors),
        largest_over=max(errors),
        too_heavy=sum(item.too_heavy > 1e-9 for item in found),
        largest_too_heavy=max(item.too_heavy for item in found),
        share_of_careful=statistics.median(item.share_of_careful for item in found),
    )


def by(found: Iterable[Case], field: str) -> dict[str, list[Case]]:
    groups: dict[str, list[Case]] = defaultdict(list)
    for item in found:
        groups[getattr(item, field)].append(item)
    return dict(sorted(groups.items()))


def noise(data: Data) -> list[tuple[str, int, float, float]]:
    """How much the e1RM of the same exercise changes from one session to the next.

    No estimate from another exercise can be expected to be closer than this.
    """
    changes: dict[str, list[float]] = defaultdict(list)
    for variant, own in data.series.items():
        exercise = data.catalog.get(variant.exercise_id)
        if exercise is None or variant.body_mass:
            continue
        for earlier, later in zip(own, own[1:], strict=False):
            if later.performed_on > earlier.performed_on:
                changes[exercise.equipment_type.value].append(abs(later.e1rm / earlier.e1rm - 1))
    return [
        (name, len(values), statistics.median(values), quantile(values, 0.8))
        for name, values in sorted(changes.items())
    ]


def second_sessions(data: Data) -> list[float]:
    """The change from the first session of an exercise to its second one, for comparison."""
    return [
        abs(own[1].e1rm / own[0].e1rm - 1)
        for variant, own in data.series.items()
        if len(own) > 1 and not variant.body_mass
    ]


def second_loads(data: Data) -> list[tuple[str, float, float]]:
    """For every exercise with two sessions: the equipment type, and how far two loads for the
    second one lie above the hardest load that it showed for the lower end of the range.

    The first load is worked out from the first session as V0.3 does after a changed range. The
    second one is the working load of the first session again.
    """
    found = []
    for variant, own in data.series.items():
        exercise = data.catalog.get(variant.exercise_id)
        if exercise is None or variant.body_mass or len(own) < 2:
            continue
        first, second = own[:2]
        repetitions = resolve_rep_range(
            variant.exercise_id, data.ranges, DEFAULT_PROGRESSION_CONFIG
        ).low
        hardest = second.e1rm / factor(repetitions) / sides(variant)
        aim = repetitions + DEFAULT_PROGRESSION_CONFIG.recalibration_reserve_reps
        wanted = first.e1rm / factor(aim) / sides(variant)
        scale = load_scale(
            convention=variant.convention,
            exercise_type=exercise.equipment_type,
            device=None,
            history_kg=(),
            config=DEFAULT_PROGRESSION_CONFIG,
        )
        chosen = at_or_easier(scale, Decimal(str(round(wanted, 6)))).load_kg
        if chosen is None or first.recorded_load is None:
            continue
        found.append(
            (
                exercise.equipment_type.value,
                float(chosen) / hardest - 1,
                first.recorded_load / hardest - 1,
            )
        )
    return found


def second_rows(data: Data) -> list[tuple[object, ...]]:
    loads = second_loads(data)
    kinds = {
        "free weights": {item.value for item in FREE},
        "machines and cables": {name for name, _, _ in loads} - {item.value for item in FREE},
    }
    rows = []
    for kind, types in kinds.items():
        own = [item for item in loads if item[0] in types]
        for place, name in ((1, "worked out from the first session"), (2, "the same load again")):
            values = [item[place] for item in own]
            if values:
                heavy = [value for value in values if value > 0]
                rows.append(
                    (
                        f"{kind}, {name}",
                        len(values),
                        percent(statistics.median(values), signed=True),
                        f"{len(heavy)} of {len(values)}",
                        percent(max(values), signed=True),
                    )
                )
    return rows


def quantile(values: Sequence[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))]


def percent(value: float, *, signed: bool = False) -> str:
    return f"{100 * value:+.0f}%" if signed else f"{100 * value:.0f}%"


HEADER = (
    "Kind of pair",
    "Cases",
    "Exercises",
    "Median error",
    "Median absolute error",
    "Largest overestimate",
    "Start too heavy",
    "Largest excess",
    "Start ÷ careful load",
)


def summary_row(name: str, found: Sequence[Case]) -> tuple[object, ...]:
    item = summarize(found)
    return (
        name,
        item.cases,
        item.exercises,
        percent(item.median_error, signed=True),
        percent(item.median_absolute),
        percent(item.largest_over, signed=True),
        f"{item.too_heavy} of {item.cases}",
        percent(item.largest_too_heavy, signed=True),
        percent(item.share_of_careful),
    )


def kind_table(
    found: Sequence[Case], *, field: str = "kind", verdict: bool = False, total: bool = True
) -> list[str]:
    if not found:
        return ["No case."]
    groups = by(found, field)
    if total:
        groups["**All**"] = list(found)
    rows = [summary_row(name, own) for name, own in groups.items()]
    if verdict:
        texts = [summarize(own).verdict for own in groups.values()]
        rows = [(*row, text) for row, text in zip(rows, texts, strict=True)]
        return table((*HEADER, "Threshold"), rows)
    return table(HEADER, rows)


def lowest(found: Iterable[Case]) -> list[Case]:
    """For each session the source with the lowest estimate instead of the most similar one."""
    best: dict[tuple[Variant, date], Case] = {}
    for item in found:
        key = item.target.variant, item.target.performed_on
        if key not in best or item.estimated < best[key].estimated:
            best[key] = item
    return list(best.values())


def design_rows(pairs: Sequence[Case]) -> list[tuple[object, ...]]:
    """The rule of the plan, in both groups: the lowest estimate from the similar exercises there."""
    rows = []
    for group, own in by(pairs, "group").items():
        for sample, chosen in (
            ("first sessions", lowest(item for item in own if item.first)),
            ("every session", lowest(own)),
        ):
            if chosen:
                verdict = summarize(chosen).design_verdict if sample == "first sessions" else "–"
                rows.append((*summary_row(f"{group}, {sample}", chosen), verdict))
    return rows


def variant_rows(data: Data) -> list[tuple[object, ...]]:
    """How the first sessions change with each choice of the rule."""
    rows = []
    found = lowest(item for item in cases(data, all_sources=True) if item.first)
    if found:
        rows.append(summary_row("the lowest of all similar exercises", found))
    for similarity in SIMILARITIES:
        found = [item for item in cases(data, Rule(similarity=similarity)) if item.first]
        if found:
            rows.append(summary_row(f"similarity from {similarity}", found))
    found = [item for item in cases(data, Rule(converted=False)) if item.first]
    if found:
        rows.append(summary_row("without the factor for dumbbells", found))
    for margin in MARGINS:
        found = [item for item in cases(data, Rule(margin=margin)) if item.first]
        if found:
            rows.append(summary_row(f"margin {percent(margin)}", found))
    return rows


def case_rows(data: Data, found: Iterable[Case]) -> list[tuple[object, ...]]:
    return [
        (
            data.names[item.target.variant.exercise_id],
            data.names[item.source.exercise_id],
            item.kind,
            item.target.performed_on.isoformat(),
            f"{item.target.recorded_load:g} kg" if item.target.recorded_load is not None else "–",
            f"{item.careful_load:.1f} kg",
            f"{item.start_load:g} kg",
            percent(item.error, signed=True),
            percent(item.too_heavy, signed=True),
        )
        for item in sorted(found, key=lambda item: -item.error)
    ]


def second_text(data: Data) -> list[str]:
    changes = second_sessions(data)
    if not changes:
        return ["No exercise has a second session."]
    return [
        f"From the first session of an exercise to its second one: {len(changes)} exercises, "
        f"median change {percent(statistics.median(changes))}, 80th percentile "
        f"{percent(quantile(changes, 0.8))}."
    ]


def render(data: Data, manifest: Mapping[str, str], *, private: bool) -> str:
    chosen = cases(data)
    first = [item for item in chosen if item.first]
    every_pair = cases(data, all_sources=True)
    pairs = [item for item in every_pair if item.first]
    loaded = {
        variant.exercise_id
        for variant in data.series
        if variant.convention != LoadingConvention.BODYWEIGHT
    }
    covered = {item.target.variant.exercise_id for item in first}
    lines = ["# Careful start replay", ""]
    if private:
        lines += ["Private: personal training data.", ""]
    else:
        lines += [
            "How well the first load of an exercise can be estimated from similar exercises, for "
            "[the plan of own training plans](../docs/plans/own-plan.md). Generated by "
            "`research/careful_start_replay.py`.",
            "",
            "**The demo is synthetic.** Its author chose the starting strength of every exercise, "
            "so the errors below describe those choices and not real ratios between exercises. The "
            "demo checks the procedure. Only a real history can pass or fail the threshold.",
            "",
        ]
    lines += table(("Manifest", "Value"), manifest.items())
    lines += [
        "",
        "## Rule and threshold",
        "",
        "Fixed before any result was read:",
        "",
        "- **Similar exercise:** the same movement pattern and mechanics, and a cosine of the muscle "
        f"weights of at least {MIN_SIMILARITY}. The most similar one is used; then one with the "
        "same equipment type, then the one trained last.",
        f"- **Its strength:** the median raw e1RM of its last {SOURCE_SESSIONS} sessions, none older "
        f"than {SOURCE_DAYS} days, for both hands or legs together.",
        f"- **From a barbell to dumbbells:** × {BARBELL_TO_DUMBBELL}. No factor raises a load.",
        f"- **Start load:** for the lower end of the range with {RESERVE_REPS} repetitions in "
        f"reserve, less {percent(MARGIN)}, rounded down to an available load.",
        "- **Error:** the estimated e1RM against the e1RM that the session showed. Recorded RIR is "
        "not used, so the shown e1RM is a lower bound and overestimates look larger than they are.",
        "- **Start too heavy:** above the load that the session supports for the lower end of the "
        "range without any reserve.",
        f"- **Threshold** for a kind of pair, on first sessions: at least {MIN_CASES} exercises, a "
        f"median absolute error of at most {percent(MAX_MEDIAN_ERROR)}, at most "
        f"{percent(MAX_TOO_HEAVY_SHARE)} of the starts too heavy and none by more than "
        f"{percent(MAX_TOO_HEAVY)}.",
        "",
        "## First sessions",
        "",
        f"{len(covered)} of {len(loaded)} exercises with a load had a similar exercise trained "
        "before their first session. For the others there is no estimate.",
        "",
        *kind_table(first, verdict=True),
        "",
        "The same cases in three groups, and by direction. These two tables were added after the "
        "first look at the results.",
        "",
        *kind_table(first, field="group", verdict=True, total=False),
        "",
        *kind_table(first, field="direction", total=False),
        "",
        "## First sessions, every similar exercise",
        "",
        "One case for each similar exercise instead of the best one, to see more pairs.",
        "",
        *kind_table(pairs),
        "",
        "## The rule of the plan",
        "",
        "**Chosen after the first look at the results**, so this table describes the data it was "
        "found in. The start load comes from the lowest estimate of all similar exercises of the "
        "same group. The plan takes only pairs of free weights with at least one dumbbell exercise. "
        "The threshold, on first sessions: at least "
        f"{DESIGN_MIN_CASES} exercises, at most {percent(MAX_TOO_HEAVY_SHARE)} of the starts too "
        f"heavy, none by more than {percent(MAX_TOO_HEAVY)}, and a median start of at least "
        f"{percent(DESIGN_MIN_SHARE)} of the careful load.",
        "",
        *(
            table((*HEADER, "Threshold"), rows)
            if (rows := design_rows(every_pair))
            else ["No case."]
        ),
        "",
        "## Every session, with the history of the exercise hidden",
        "",
        "Cases of one exercise depend on each other, so these numbers decide nothing.",
        "",
        *kind_table(chosen),
        "",
        "## Other values of the rule",
        "",
        "First sessions, best similar exercise. Read after the threshold was fixed; nothing was "
        "tuned.",
        "",
        *table(("Rule", *HEADER[1:]), variant_rows(data)),
        "",
        "## Change between two sessions of the same exercise",
        "",
        "The absolute change of the e1RM from one session to the next. An estimate from another "
        "exercise cannot be expected to be closer than this.",
        "",
        *table(
            ("Equipment type", "Pairs of sessions", "Median", "80th percentile"),
            ((name, count, percent(mid), percent(high)) for name, count, mid, high in noise(data)),
        ),
        "",
        *second_text(data),
        "",
        "## The load of the second session",
        "",
        "Two ways to choose it after a single session, against the hardest load that the second "
        "session showed for the lower end of the range. Worked out: from the e1RM of the first "
        "session for two repetitions above the lower end, as V0.3 does after a changed range. These "
        "first loads were chosen by the person, not by a careful start.",
        "",
        *table(
            ("Load", "Exercises", "Median above the hardest load", "Too heavy", "Largest excess"),
            second_rows(data),
        ),
        "",
        "## Cases",
        "",
        "First sessions, the largest overestimate first.",
        "",
        *table(
            (
                "Exercise",
                "Estimated from",
                "Kind",
                "Date",
                "Working load",
                "Careful load of the session",
                "Start load",
                "Error",
                "Above the hardest load",
            ),
            case_rows(data, first),
        ),
        "",
    ]
    return "\n".join(lines)


# Input.


def data_of(history: object) -> Data:
    options = history.options
    return Data(
        series=points(history.observations, options["body_mass"]),
        catalog={entry.exercise_id: entry for entry in history.catalog},
        names=history.names,
        ranges=options["user_ranges"],
    )


def run(
    database: Path | None,
    output: Path,
    *,
    user_id: str,
    settings: Settings | None = None,
    progress: Callable[[str], None] = lambda text: None,
) -> Path:
    settings = settings or Settings()
    output = base.check_output(output, private=database is not None, database=database)
    manifest = {"strength model": DEFAULT_MODEL.version, "base commit (HEAD)": base.commit()}
    if database is None:
        with tempfile.TemporaryDirectory(prefix="ast-careful-start-"):
            history, demo = planning.demo_history(user_id=user_id, settings=settings)
        manifest = {
            "input": base.DEMO_LABEL,
            "seed": str(demo.DEFAULT_SEED),
            "end date": demo.DEFAULT_END.isoformat(),
        } | manifest
    else:
        history = planning.load_history(database, user_id=user_id, settings=settings)
        manifest = {"input": base.OWN_LABEL} | manifest
    progress("estimates")
    report = render(data_of(history), manifest, private=database is not None)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding="utf-8", newline="\n")
    return output


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--database", type=Path, help="SQLite database to read (read-only)")
    parser.add_argument("--output", type=Path, help="Markdown report to write")
    options = parser.parse_args(argv)
    default = DEMO_REPORT if options.database is None else PRIVATE_REPORT
    written = run(
        options.database,
        options.output or default,
        user_id=current_user_id(),
        progress=lambda text: print(f"… {text}", flush=True),
    )
    print(f"Wrote {written}.")


if __name__ == "__main__":
    main()
