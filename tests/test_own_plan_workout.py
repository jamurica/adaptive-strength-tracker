"""The workout of a module of an own plan: what the plan decides and what AST adds.

Pure rules on a synthetic history (``ast-own-plan-v4``, docs/plans/own-plan.md, section 4).
"""

import random
from collections.abc import Iterable, Mapping
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal as D

import pytest
from ast_app.analytics import SetObservation
from ast_app.analytics.loads import DeviceProfile
from ast_app.analytics.progression import Action, RangeSource, RepRange, recommend_next
from ast_app.domain import EquipmentType, LoadingConvention, PlanMuscle
from ast_app.planning import CatalogExercise, Gym, RegionMap, WorkoutSize, prepare
from ast_app.planning.lighter import LighterShares, lighter_target
from ast_app.planning.own_plan import (
    DoneWorkout,
    Likeness,
    PlanLine,
    PlanModule,
    PlanRevision,
    Progress,
    follow,
)
from ast_app.planning.own_workout import (
    ModuleWorkout,
    PlannedItem,
    TargetSources,
    kept_in_every_module,
    line_targets,
    named_exercises,
    own_plan_rules,
    propose_module,
)
from test_planning import CATALOG, DAY, SLUGS, starter_id, upper_history, workout

RULES = own_plan_rules()
SIZE = WorkoutSize(exercises=5, sets=3, sessions_per_week=2.5)
BENCH, ROW, PRESS = "barbell-bench-press", "seated-cable-row", "barbell-overhead-press"
SQUAT, DEADLIFT, FLAT = "barbell-back-squat", "barbell-deadlift", "flat-dumbbell-bench-press"


def likeness(catalog: Iterable[CatalogExercise] = CATALOG) -> Likeness:
    regions = RegionMap(RULES)
    muscles = {item.exercise_id: item.muscles for item in catalog}
    return Likeness(
        muscles=muscles,
        primary={name: regions.primary(shares) for name, shares in muscles.items()},
    )


def line(what: str, sets: int | None = None, reps: str = "", **values: object) -> PlanLine:
    """A slug or a muscle with a star, sets and a range such as "5-8"."""
    low_high = tuple(int(part) for part in reps.split("-")) if reps else None
    common = {"sets": sets, "rep_range": low_high, **values}
    if what.startswith("*"):
        return PlanLine(muscle=PlanMuscle(what[1:]), **common)
    return PlanLine(exercise_id=starter_id(what), **common)


def plan(
    modules: Mapping[str, list[PlanLine]], *, order: str = "", **values: object
) -> PlanRevision:
    return PlanRevision(
        number=1,
        places=tuple(order or modules),
        modules=tuple(PlanModule(label=key, lines=tuple(rows)) for key, rows in modules.items()),
        **values,
    )


def done(history: Iterable[SetObservation]) -> list[DoneWorkout]:
    found: dict[str, list[SetObservation]] = {}
    for item in history:
        found.setdefault(item.workout_id, []).append(item)
    return [
        DoneWorkout(
            workout_id=name,
            performed_on=items[0].performed_on,
            exercises=tuple(dict.fromkeys(item.key.exercise_id for item in items)),
        )
        for name, items in found.items()
    ]


def progress_of(revision: PlanRevision, history: Iterable[SetObservation], **values) -> Progress:
    return follow([revision], done(history), likeness(), **values)


def propose(
    modules: Mapping[str, list[PlanLine]],
    history: Iterable[SetObservation] = (),
    label: str = "A",
    *,
    known_on: date | None = DAY - timedelta(days=1),
    as_of: date = DAY,
    gym: Gym | None = None,
    instead: Mapping[int, str] | None = None,
    swapped: Mapping[tuple[str, str], str] | None = None,
    catalog: Iterable[CatalogExercise] = CATALOG,
    order: str = "",
    answers: Mapping[str, str] | None = None,
    **sources: object,
) -> ModuleWorkout:
    history = list(history)
    progress = progress_of(plan(modules, known_on=known_on, order=order), history, marks=answers)
    kept = kept_in_every_module(progress, swapped)
    source = TargetSources(**sources)
    inputs = prepare(
        history,
        catalog,
        as_of=as_of,
        size=SIZE,
        gym=gym,
        devices=source.devices,
        user_ranges=source.user_ranges,
        saved_ranges=source.saved_ranges,
        body_mass=source.body_mass,
        config=RULES,
        named=named_exercises(progress, kept),
    )
    return propose_module(
        inputs,
        source,
        progress,
        label,
        kept=kept,
        instead={index: starter_id(name) for index, name in (instead or {}).items()},
        config=RULES,
    )


def only(found: ModuleWorkout) -> PlannedItem:
    [item] = found.items
    return item


def name(item: PlannedItem) -> str:
    return SLUGS[item.item.exercise_id]


def codes(item: PlannedItem) -> list[str]:
    return [entry.code for entry in item.item.reasons]


def values(item: PlannedItem, code: str) -> dict:
    return next(entry.values for entry in item.item.reasons if entry.code == code)


def others(item: PlannedItem) -> list[str]:
    return [SLUGS[entry.candidate.exercise_id] for entry in item.item.substitutes]


# The plan decides the exercises, their order and their sets.


def test_named_exercises_stay_in_their_order_with_the_sets_and_range_of_the_line() -> None:
    # Two presses for the chest, five sets of one: no limit of a proposed workout applies.
    found = propose(
        {"A": [line(BENCH, 5, "5-8"), line("incline-dumbbell-press", 4, "8-12"), line(ROW)]},
        upper_history(),
    )
    assert [name(item) for item in found.items] == [BENCH, "incline-dumbbell-press", ROW]
    bench, incline, row = (item.item.candidate for item in found.items)
    assert (bench.sets, bench.rep_low, bench.rep_high) == (5, 5, 8)
    assert (incline.sets, incline.rep_low, incline.rep_high) == (4, 8, 12)
    # What the line leaves open comes from the usual size and the usual range.
    assert (row.sets, row.rep_low, row.rep_high) == (3, 8, 10)
    assert {item.item.place for item in found.items} == {"plan"}
    assert found.proposal.version == "ast-own-plan-v4"


def test_loads_are_those_of_v03_with_the_range_of_the_line() -> None:
    history = upper_history()
    bench = only(propose({"A": [line(BENCH, 3, "5-8")]}, history)).item.candidate
    own = [item for item in history if item.key.exercise_id == starter_id(BENCH)]
    expected = recommend_next(
        bench.key, own, as_of=DAY, rep_range=RepRange(5, 8, RangeSource.USER)
    ).target
    assert expected is not None
    assert (bench.load_kg, bench.target_reps) == (expected.load_kg, expected.target_reps)
    assert (bench.load_kg, bench.target_reps) == (80, 7)


def test_a_changed_range_works_the_load_out_again() -> None:
    history = [
        item
        for number in range(4)
        for item in workout(DAY - timedelta(days=4 + 7 * number), {DEADLIFT: ("155", [4, 4, 3])})
    ]
    as_before = only(propose({"A": [line(DEADLIFT, 3, "3-6")]}, history)).item.candidate
    assert as_before.load_kg == 155
    higher = only(propose({"A": [line(DEADLIFT, 3, "6-10")]}, history)).item.candidate
    assert higher.recommendation is not None
    assert higher.recommendation.action == Action.RECALIBRATE
    assert (higher.load_kg, higher.target_reps) == (135, 6)


def test_fewer_sets_are_only_suggested_and_discomfort_stays_in_sight() -> None:
    history = workout(DAY - timedelta(days=9), {BENCH: ("80", [6, 6, 6])})
    history += workout(
        DAY - timedelta(days=5), {BENCH: ("80", [6, 6])}, discomfort={BENCH: 3}, label="-late"
    )
    item = only(propose({"A": [line(BENCH, 4, "5-8")]}, history))
    assert (name(item), item.item.candidate.sets) == (BENCH, 4)
    assert codes(item)[0] == "plan_discomfort"
    assert values(item, "plan_discomfort") == {
        "exercise_id": starter_id(BENCH),
        "discomfort": 3,
        "days_since": 5,
    }
    assert values(item, "plan_sets_kept") == {"sets": 4, "suggested": 2}
    # Without sets in the plan, V0.3 has its way as in every proposal.
    free = only(propose({"A": [line(BENCH, None, "5-8")]}, history))
    assert free.item.candidate.sets == 2 and "plan_sets_kept" not in codes(free)
    assert codes(free)[0] == "plan_discomfort"


def test_a_region_trained_yesterday_is_only_a_note() -> None:
    history = [*upper_history(), *workout(DAY - timedelta(days=1), {FLAT: ("30", [10, 10])})]
    item = only(propose({"A": [line(BENCH, 3)]}, history))
    assert values(item, "plan_trained_recently") == {"region": "chest", "days_since": 1}
    later = only(propose({"A": [line(BENCH, 3)]}, history, as_of=DAY + timedelta(days=1)))
    assert "plan_trained_recently" not in codes(later)


def test_a_region_that_starts_again_keeps_its_sets_and_gets_no_more_load() -> None:
    history = [
        item
        for number in range(4)
        for item in workout(DAY - timedelta(days=36 * (number + 1)), {SQUAT: ("100", [8, 8, 8])})
    ]
    item = only(propose({"A": [line(SQUAT, 4, "5-8")]}, history))
    candidate = item.item.candidate
    assert (candidate.sets, candidate.target_rir, candidate.load_kg) == (4, 3, 100)
    assert values(item, "plan_careful_start")["days_since"] == 36


# Without history: no load is invented (decisions 1 and 2).


def test_without_history_there_is_no_load_and_nothing_similar_to_show() -> None:
    item = only(propose({"A": [line(BENCH, 3, "5-8")]}))
    candidate = item.item.candidate
    assert (candidate.load_kg, candidate.target_reps, candidate.target_rir) == (None, None, 3)
    assert item.similar == () and codes(item) == ["no_history"]
    assert all(entry.candidate.load_kg is None for entry in item.item.substitutes)


def test_two_similar_exercises_show_their_last_results_and_no_load() -> None:
    history = workout(DAY - timedelta(days=20), {BENCH: ("90", [6, 6, 5])})
    history += workout(DAY - timedelta(days=12), {BENCH: ("80", [8, 7, 6])}, label="-b")
    history += workout(
        DAY - timedelta(days=8),
        {"incline-dumbbell-press": ("30", [9, 8]), "push-up": (None, [20]), PRESS: ("50", [6])},
        label="-c",
    )
    history += workout(DAY - timedelta(days=400), {"machine-chest-fly": ("40", [12])}, label="-d")
    item = only(propose({"A": [line(FLAT, 3, "8-12")]}, history))
    assert item.item.candidate.load_kg is None and "plan_start_load" not in codes(item)
    shown = {
        SLUGS[result.exercise_id]: (
            result.session.performed_on,
            [(entry.weight_kg, entry.repetitions) for entry in result.session.working],
        )
        for result in item.similar
    }
    # Two at most, the last session of each as it was recorded. No press for the shoulders.
    assert len(shown) == 2 and set(shown) <= {BENCH, "incline-dumbbell-press", "push-up"}
    if BENCH in shown:
        assert shown[BENCH] == (DAY - timedelta(days=12), [(80, 8), (80, 7), (80, 6)])


def test_a_start_load_is_used_until_there_is_a_result() -> None:
    row = line(FLAT, 3, "8-12", start_load_kg=D(22), loading_convention=LoadingConvention.PER_HAND)
    first = only(propose({"A": [row]}))
    candidate = first.item.candidate
    assert (candidate.load_kg, candidate.target_rir, candidate.target_reps) == (22, 3, None)
    assert codes(first) == ["plan_start_load"]
    # Logged another way, the number would mean something else.
    other = replace(row, loading_convention=LoadingConvention.TOTAL)
    assert only(propose({"A": [other]})).item.candidate.load_kg is None
    # A substitute never takes it.
    assert all(entry.candidate.load_kg is None for entry in first.item.substitutes)
    # With a history the start load says nothing.
    history = [
        item
        for number in (3, 7)
        for item in workout(DAY - timedelta(days=number), {FLAT: ("30", [10, 10, 10])})
    ]
    assert only(propose({"A": [row]}, history)).item.candidate.load_kg == 30


@pytest.mark.parametrize(
    ("load", "reps", "expected", "aim"),
    [
        # 24 kg for 10: two repetitions above the lower end give the same load again.
        ("24", [10, 10, 10], 24, 11),
        # The same with 40 kg, which a rest of the division made 38 kg.
        ("40", [10, 10, 10], 40, 11),
        # Much too light: the load follows the result at once, not one repetition at a time.
        # 30.3 kg for one repetition is 22.7 kg for ten.
        ("20", [14, 14, 14], 22, 8),
        # Beyond the estimate, at the top of the range: one step up, as in V0.3.
        ("20", [18, 18, 18], 22, 8),
        # Too heavy: less.
        ("30", [6, 6, 5], 26, 8),
    ],
)
def test_the_second_session_takes_its_load_from_the_first_result(
    load: str, reps: list[int], expected: int, aim: int
) -> None:
    history = workout(DAY - timedelta(days=4), {FLAT: (load, reps)})
    row = line(FLAT, 3, "8-12", start_load_kg=D(14), loading_convention=LoadingConvention.PER_HAND)
    item = only(propose({"A": [row]}, history))
    candidate = item.item.candidate
    assert (candidate.load_kg, candidate.target_reps) == (expected, aim)
    assert "plan_second_session" in codes(item) and item.similar == ()


def test_a_first_result_in_the_range_of_the_plan_keeps_its_load() -> None:
    history = workout(DAY - timedelta(days=4), {BENCH: ("80", [9, 8, 8])})
    item = only(propose({"A": [line(BENCH, 3, "8-12")]}, history))
    assert (item.item.candidate.load_kg, item.item.candidate.target_reps) == (80, 9)
    assert codes(item) == ["plan_second_session"]
    # Also the first light day, from which a line of a new plan begins.
    history = bench_days((7, LIGHT_DAY), (3, HEAVY_DAY))
    assert begins(history, "B") == (Action.INCREASE_REPS, 75, 12, 7)


def test_from_the_second_session_on_v03_decides_alone() -> None:
    history = [
        item
        for number in (3, 7)
        for item in workout(DAY - timedelta(days=number), {FLAT: ("24", [12, 12, 12])})
    ]
    item = only(propose({"A": [line(FLAT, 3, "8-12")]}, history))
    recommendation = item.item.candidate.recommendation
    assert recommendation is not None and recommendation.action == Action.INCREASE_LOAD
    assert codes(item) == ["v03_target"]


def test_a_single_session_changes_nothing_outside_a_plan() -> None:
    history = workout(DAY - timedelta(days=4), {FLAT: ("24", [10, 10, 10])})
    key = history[0].key
    usual = RepRange(8, 12, RangeSource.DEFAULT)
    assert recommend_next(key, history, as_of=DAY, rep_range=usual).target is None
    assert recommend_next(key, history, as_of=DAY, rep_range=usual, from_first=True).target
    longer = [*history, *workout(DAY - timedelta(days=9), {FLAT: ("24", [9, 9, 9])})]
    assert recommend_next(key, longer, as_of=DAY, rep_range=usual) == recommend_next(
        key, longer, as_of=DAY, rep_range=usual, from_first=True
    )


def test_a_first_session_with_discomfort_or_long_ago_is_no_reason_for_more() -> None:
    row = [line(FLAT, 3, "8-12")]
    light = {FLAT: ("20", [18, 18, 18])}
    hurt = workout(DAY - timedelta(days=4), light, discomfort={FLAT: 3})
    item = only(propose({"A": row}, hurt))
    assert item.item.candidate.load_kg == 20 and codes(item)[0] == "plan_discomfort"
    long_ago = only(propose({"A": row}, workout(DAY - timedelta(days=60), light)))
    assert long_ago.item.candidate.load_kg is not None
    assert long_ago.item.candidate.load_kg < 20
    # Body weight has no load to work out, only repetitions.
    pull_ups = only(
        propose(
            {"A": [line("pull-up", 3, "6-12")]},
            workout(DAY - timedelta(days=4), {"pull-up": (None, [7, 6, 6])}),
        )
    )
    assert (pull_ups.item.candidate.load_kg, pull_ups.item.candidate.target_reps) == (None, 7)


# Comparison groups: a plan never splits a history (condition of the user).


def test_a_history_without_equipment_stays_one_group() -> None:
    """The plan has no device in it, so every exercise goes on in the group trained last."""
    history = upper_history()
    assert {item.key.equipment_id for item in history} == {None}
    found = propose(
        {"A": [line(BENCH, 3, "5-8"), line("*back", 3), line("*shoulders", 3), line("*biceps")]},
        history,
    )
    groups = {item.key for item in history}
    proposed = [item.item.candidate for item in found.items]
    proposed += [entry.candidate for item in found.items for entry in item.item.substitutes]
    logged = {key.exercise_id for key in groups}
    assert len([item for item in proposed if item.exercise_id in logged]) >= 4
    for item in proposed:
        assert item.key.equipment_id is None
        if item.exercise_id in logged:
            assert item.key in groups


def test_an_exercise_goes_on_in_the_group_trained_last() -> None:
    def day(ago: int, equipment: dict[str, str] | None) -> list[SetObservation]:
        return workout(DAY - timedelta(days=ago), {BENCH: ("80", [6, 6, 6])}, equipment=equipment)

    with_device, without = {BENCH: "bar"}, None
    history = [*day(10, with_device), *day(7, with_device), *day(4, without), *day(3, without)]
    item = only(propose({"A": [line(BENCH, 3, "5-8")]}, history))
    assert item.item.candidate.key.equipment_id is None
    history = [*day(10, without), *day(7, without), *day(3, with_device)]
    item = only(propose({"A": [line(BENCH, 3, "5-8")]}, history))
    assert item.item.candidate.key.equipment_id == "bar"


# The same exercise in two modules, heavy and light.


def test_two_ranges_of_one_exercise_go_on_apart() -> None:
    modules = {
        "A": [line(BENCH, 4, "4-6"), line(ROW, 3)],
        "B": [line(BENCH, 3, "10-15"), line(SQUAT)],
    }
    history = []
    for number in range(3):
        start = DAY - timedelta(days=21 - 7 * number)
        history += workout(start, {BENCH: ("90", [5, 5, 5]), ROW: ("50", [10])})
        history += workout(
            start + timedelta(days=3), {BENCH: ("65", [12, 12, 12]), SQUAT: ("100", [6])}
        )
    before = DAY - timedelta(days=60)
    heavy = propose(modules, history, "A", known_on=before).items[0].item.candidate
    light = propose(modules, history, "B", known_on=before).items[0].item.candidate
    assert (heavy.load_kg, heavy.target_reps) == (90, 6)
    assert (light.load_kg, light.target_reps) == (65, 13)
    # A plan that begins after them has the same loads: each line starts from the last day that fits.
    for label, expected in (("A", heavy), ("B", light)):
        found = propose(modules, history, label).items[0].item.candidate
        assert (found.load_kg, found.target_reps) == (expected.load_kg, expected.target_reps)


def test_the_only_result_of_the_other_module_is_still_a_result() -> None:
    modules = {"A": [line(BENCH, 4, "4-6"), line(ROW)], "B": [line(BENCH, 3, "10-15"), line(SQUAT)]}
    history = workout(DAY - timedelta(days=3), {BENCH: ("60", [12, 12, 12]), SQUAT: ("100", [6])})
    item = propose(modules, history, "A", known_on=DAY - timedelta(days=60)).items[0]
    assert item.item.candidate.load_kg is not None and item.item.candidate.load_kg > 60


HEAVY_LIGHT = {
    "A": [line(BENCH, 3, "5-8"), line(ROW, 3)],
    "B": [line(BENCH, 3, "10-12"), line("leg-press", 3)],
    "C": [line(PRESS, 3), line(DEADLIFT, 3)],
}


def heavy_and_light(
    modules: Mapping[str, list[PlanLine]] = HEAVY_LIGHT, *, last: int = 3
) -> list[SetObservation]:
    """Two rounds of the plan: 100 kg on the heavy day and 75 kg on the light one."""
    days = [DAY - timedelta(days=back) for back in (last + 14, last + 10, last + 7, last + 3)]
    entries = [
        {BENCH: ("100", [6, 6, 6]), ROW: ("70", [8, 8, 8])},
        {BENCH: ("75", [10, 10, 10]), "leg-press": ("150", [9, 9, 9])},
        {BENCH: ("100", [7, 7, 7]), ROW: ("70", [9, 9, 9])},
        {BENCH: ("75", [11, 11, 11]), "leg-press": ("150", [10, 9, 9])},
    ]
    return [
        item
        for day, entry in zip(days, entries, strict=True)
        for item in workout(day, entry, label="-round")
    ]


def lines_of_bench(
    history: Iterable[SetObservation], modules: Mapping[str, list[PlanLine]] = HEAVY_LIGHT, **more
) -> list[tuple]:
    found = []
    for label in ("A", "B"):
        done = propose(modules, history, label, known_on=DAY - timedelta(days=40), **more)
        item = done.items[0].item.candidate
        found.append((item.recommendation.action, item.load_kg, item.target_reps))
    return found


@pytest.mark.parametrize(
    "entry",
    [
        # Nothing but the bench press is no module, so AST does not know whose session it was.
        {BENCH: ("75", [12, 12, 12])},
        {BENCH: ("75", [7, 6, 6])},
        {BENCH: ("60", [15, 15, 15])},
        {BENCH: ("100", [8, 8, 8])},
        {BENCH: ("105", [4, 4, 4])},
        # Something more in the third module, which has no line for it.
        {PRESS: ("40", [8, 8, 8]), DEADLIFT: ("150", [5, 5, 5]), BENCH: ("70", [12, 12, 12])},
        {PRESS: ("40", [8, 8, 8]), DEADLIFT: ("150", [5, 5, 5]), BENCH: ("102.5", [5, 5, 5])},
        # Between the two: heavier than a light day, with few repetitions.
        {BENCH: ("87.5", [9, 9, 9])},
    ],
)
def test_a_session_of_one_kind_moves_no_line_of_the_other(entry: dict) -> None:
    """In a heavy and a light module, whatever workout the session was in (DECISIONS 108)."""
    before = lines_of_bench(heavy_and_light())
    assert before == [
        (Action.INCREASE_REPS, D(100), 8),
        (Action.INCREASE_REPS, D(75), 12),
    ]
    history = [*heavy_and_light(), *workout(DAY - timedelta(days=2), entry, label="-more")]
    after = lines_of_bench(history)
    load = float(entry[BENCH][0])
    heavy, light = load >= 90, load < 80
    assert (after[0] == before[0], after[1] == before[1]) == (not heavy, not light)


def test_two_days_with_the_same_exercises_go_on_apart_without_an_answer() -> None:
    """Both modules fit every workout, so AST asks. The loads do not mix until then."""
    modules = {
        "A": [line(BENCH, 3, "5-8"), line(ROW, 3, "5-8")],
        "B": [line(BENCH, 3, "10-12"), line(ROW, 3, "10-12")],
    }
    history = []
    for back, load, reps in ((16, "100", 6), (12, "75", 10), (9, "100", 7), (5, "75", 11)):
        entry = {BENCH: (load, [reps] * 3), ROW: (load, [reps] * 3)}
        history += workout(DAY - timedelta(days=back), entry, label="-round")
    assert lines_of_bench(history, modules) == [
        (Action.INCREASE_REPS, D(100), 8),
        (Action.INCREASE_REPS, D(75), 12),
    ]


def test_a_light_session_does_not_count_for_the_heavy_line_before_the_light_one_began() -> None:
    history = heavy_and_light()
    heavy = [item for item in history if item.weight_kg != D(75)]
    before = lines_of_bench(heavy)[0]
    for reps in (12, 7):
        more = workout(DAY - timedelta(days=2), {BENCH: ("70", [reps] * 3)}, label="-more")
        assert lines_of_bench([*heavy, *more])[0] == before


def test_a_real_decline_works_as_before_and_the_other_line_ends_a_break() -> None:
    weaker = [
        item
        for back in (10, 3)
        for item in workout(
            DAY - timedelta(days=back),
            {BENCH: ("100", [4, 4, 3]), ROW: ("70", [8, 8, 8])},
            label="-weak",
        )
    ]
    heavy, light = lines_of_bench([*heavy_and_light(last=14), *weaker])
    assert (heavy, light[1]) == ((Action.DECREASE_LOAD, D(95), 5), D(75))
    # Only the light day went on. The exercise was done, so the heavy line had no break either.
    later = [
        item
        for back in (30, 23, 16, 9, 2)
        for item in workout(
            DAY - timedelta(days=back),
            {BENCH: ("75", [11, 11, 11]), "leg-press": ("150", [9, 9, 9])},
            label="-light",
        )
    ]
    heavy, light = lines_of_bench([*heavy_and_light(last=33), *later])
    assert (heavy, light) == (
        (Action.INCREASE_REPS, D(100), 8),
        (Action.INCREASE_REPS, D(75), 12),
    )
    # After two months off, one light day does not bring back the heavy load of before.
    heavy = lines_of_bench([*heavy_and_light(last=60), *later[-2:]])[0]
    assert heavy[:2] == (Action.RECALIBRATE_BREAK, D(90))
    # When both stopped, both restart.
    assert [item[0] for item in lines_of_bench(heavy_and_light(last=33))] == [
        Action.RECALIBRATE_BREAK,
        Action.RECALIBRATE_BREAK,
    ]


def bench_after_a_change(
    before: Mapping[str, list[PlanLine]],
    after: Mapping[str, list[PlanLine]],
    history: Iterable[SetObservation],
) -> dict[str, tuple[Action, D | None, int | None]]:
    """The bench press of each module when the plan was changed after the last workout."""
    history = list(history)
    old = plan(before, known_on=DAY - timedelta(days=40))
    new = replace(plan(after, known_on=DAY - timedelta(days=1)), number=2)
    progress = follow([old, new], done(history), likeness())
    inputs = prepare(
        history, CATALOG, as_of=DAY, size=SIZE, config=RULES, named=named_exercises(progress, {})
    )
    found = {}
    for label in ("A", "B"):
        item = line_targets(inputs, TargetSources(), progress, label, config=RULES)[0]
        found[label] = (item.recommendation.action, item.load_kg, item.target_reps)
    return found


def heavy_light(heavy: str, light: str) -> dict[str, list[PlanLine]]:
    return HEAVY_LIGHT | {
        "A": [line(BENCH, 3, heavy), line(ROW, 3)],
        "B": [line(BENCH, 3, light), line("leg-press", 3)],
    }


def test_heavy_and_light_that_change_places_keep_their_loads() -> None:
    found = bench_after_a_change(HEAVY_LIGHT, heavy_light("10-12", "5-8"), heavy_and_light())
    assert {label: load for label, (_action, load, _aim) in found.items()} == {"A": 75, "B": 100}


@pytest.mark.parametrize(
    ("ranges", "entry", "label", "expected"),
    [
        # e1RM of 100 x 6: 118.1; of that the load for 10 repetitions.
        (("8-10", "12-15"), ("100", 6), "A", (Action.RECALIBRATE, D("87.5"), 8)),
        # e1RM of 75 x 11: 103.2; the load for 17 repetitions.
        (("5-8", "15-20"), ("75", 11), "B", (Action.RECALIBRATE, D("60"), 15)),
        # Heavy and light change places, so the light module goes on from the heavy session.
        (("10-12", "5-8"), ("100", 8), "B", (Action.INCREASE_LOAD, D("102.5"), 5)),
    ],
)
def test_a_workout_outside_the_plan_has_the_range_of_its_day(
    ranges: tuple[str, str], entry: tuple[str, int], label: str, expected: tuple
) -> None:
    """Its line got another range later. The session was still done in the old one."""
    load, reps = entry
    more = workout(DAY - timedelta(days=2), {BENCH: (load, [reps] * 3)}, label="-more")
    found = bench_after_a_change(HEAVY_LIGHT, heavy_light(*ranges), [*heavy_and_light(), *more])
    assert found[label] == expected


def test_after_a_change_of_the_plan_it_does_not_matter_whether_a_workout_was_counted() -> None:
    """The same bench press in its module and alone, where it fits both modules."""
    rng = random.Random(108)
    seen = set()
    for _ in range(60):
        heavy = rng.choice(["5-8", "3-5", "6-9", "8-10"])
        light = rng.choice(["12-15", "10-12", "15-20"])
        ranges = (light, heavy) if rng.random() < 0.3 else (heavy, light)
        label = rng.choice("AB")
        load, reps = ("100", rng.randint(4, 9)) if label == "A" else ("75", rng.randint(9, 15))
        beside = {ROW: ("70", [9] * 3)} if label == "A" else {"leg-press": ("150", [9] * 3)}
        entry = {BENCH: (load, [reps] * 3)}
        found = [
            bench_after_a_change(
                HEAVY_LIGHT,
                heavy_light(*ranges),
                [*heavy_and_light(), *workout(DAY - timedelta(days=2), what, label="-more")],
            )
            for what in (entry | beside, entry)
        ]
        assert found[0] == found[1], (ranges, label, entry)
        seen.add(found[0][label][0])
    assert Action.RECALIBRATE in seen and len(seen) >= 3


@pytest.mark.parametrize("same", ["one module", "equal ranges"])
def test_one_module_or_equal_ranges_read_every_session(same: str) -> None:
    second = [line(PRESS, 3)] if same == "one module" else [line(BENCH, 3, "5-8")]
    modules = HEAVY_LIGHT | {"B": [*second, line("leg-press", 3)]}
    history = heavy_and_light()
    entry = {BENCH: ("75", [12, 12, 12])}
    more = [*history, *workout(DAY - timedelta(days=2), entry, label="-more")]
    found = propose(modules, more, "A", known_on=DAY - timedelta(days=40)).items[0].item.candidate
    own = [item for item in more if item.key.exercise_id == starter_id(BENCH)]
    expected = recommend_next(
        found.key, own, as_of=DAY, rep_range=RepRange(5, 8, RangeSource.USER)
    ).target
    assert expected is not None
    assert (found.load_kg, found.target_reps) == (expected.load_kg, expected.target_reps)
    assert found.load_kg < 100


# Where a heavy or a light line of a new plan begins (v4, DECISIONS 114).

HEAVY_DAY, LIGHT_DAY = ("100", [6, 6, 6]), ("75", [11, 11, 11])


def bench_days(*days: tuple[int, tuple[str, list[int]]], **more) -> list[SetObservation]:
    """The bench press so many days ago, each time alone, so that no module had the workout."""
    return [
        item
        for back, sets in days
        for item in workout(DAY - timedelta(days=back), {BENCH: sets}, **more)
    ]


def begins(
    history: Iterable[SetObservation],
    label: str,
    modules: Mapping[str, list[PlanLine]] = HEAVY_LIGHT,
    *,
    known: int = 0,
) -> tuple:
    """Action, load, aim and the day of the session that the line of a plan goes on from."""
    item = propose(modules, history, label, known_on=DAY - timedelta(days=known)).items[0]
    found = item.item.candidate
    assert found.recommendation is not None and found.recommendation.last_session is not None
    last = found.recommendation.last_session.performed_on
    # The page names the day when it is not the last one.
    assert ("plan_line_start" in codes(item)) == bool(found.recommendation.passed_over)
    if found.recommendation.passed_over:
        assert values(item, "plan_line_start") == {"performed_on": last.isoformat()}
        assert last < max(entry.performed_on for entry in history)
    return found.recommendation.action, found.load_kg, found.target_reps, (DAY - last).days


@pytest.mark.parametrize("newest", ["heavy", "light"])
def test_each_line_of_a_new_plan_begins_from_the_last_day_that_fits(newest: str) -> None:
    back = {"heavy": (3, 7), "light": (7, 3)}[newest]
    history = bench_days(
        (21, HEAVY_DAY), (17, LIGHT_DAY), (back[0], HEAVY_DAY), (back[1], LIGHT_DAY)
    )
    assert begins(history, "A") == (Action.INCREASE_REPS, 100, 7, back[0])
    assert begins(history, "B") == (Action.INCREASE_REPS, 75, 12, back[1])


def test_a_day_that_fits_counts_for_90_days_and_then_the_last_one_decides() -> None:
    # The bench press every week, the light day only once.
    heavy = [(back, HEAVY_DAY) for back in range(5, 120, 7)]
    for back, fits in ((90, True), (91, False)):
        history = bench_days(*(day for day in heavy if day[0] > back), (back, LIGHT_DAY))
        history += bench_days(*(day for day in heavy if day[0] < back))
        action, load, _, day = begins(history, "B")
        assert day == (back if fits else 5)
        # The exercise was done every week, so there was no break (DECISIONS 115). Without a day that
        # fits, the estimate from 6 repetitions with 100 kg gives the load for the light range.
        assert (action, load) == (
            (Action.INCREASE_REPS, D(75)) if fits else (Action.RECALIBRATE, D("82.5"))
        )


def test_discomfort_on_a_later_day_still_holds_a_line_that_begins() -> None:
    history = bench_days((10, HEAVY_DAY), (7, LIGHT_DAY))
    history += bench_days((3, HEAVY_DAY), discomfort={BENCH: 3})
    assert begins(history, "B") == (Action.HOLD_DISCOMFORT, 75, 11, 7)
    # Only of the last one, as everywhere.
    history += bench_days((1, HEAVY_DAY))
    assert begins(history, "B") == (Action.INCREASE_REPS, 75, 12, 7)
    # Also when the line begins from the day with the discomfort.
    weeks = [(back, HEAVY_DAY) for back in range(53, 0, -7)]
    old = bench_days((67, LIGHT_DAY), (60, LIGHT_DAY), discomfort={BENCH: 3}) + bench_days(*weeks)
    assert begins(old, "B") == (Action.INCREASE_REPS, 75, 12, 60)


def test_a_break_is_time_without_the_exercise_in_any_range() -> None:
    """In whatever range that was, also before a line has a session of its own (DECISIONS 115)."""
    for newest, action, load in (
        (14, Action.INCREASE_REPS, 75),
        (15, Action.HOLD_AFTER_GAP, 75),
        (28, Action.HOLD_AFTER_GAP, 75),
        (29, Action.RECALIBRATE_BREAK, D("67.5")),
    ):
        history = bench_days(*((newest + back, LIGHT_DAY) for back in (14, 7)), (newest, HEAVY_DAY))
        assert begins(history, "B")[:2] == (action, load)
    # A lighter day divides the time, also in the middle: 40 days are then twice 20.
    for back, action in ((20, Action.HOLD_AFTER_GAP), (11, Action.RECALIBRATE_BREAK)):
        history = bench_days((54, LIGHT_DAY), (47, LIGHT_DAY), (40, HEAVY_DAY))
        history += light(DAY - timedelta(days=back), {BENCH: ("90", [6, 6])})
        assert begins(history, "B")[0] == action
    # It hides no break, as with one range, and neither does an ordinary day in the other range.
    history = bench_days(*((back, LIGHT_DAY) for back in (69, 62, 55)), (2, HEAVY_DAY))
    assert begins(history, "B")[:2] == (Action.RECALIBRATE_BREAK, D("67.5"))
    history = bench_days((62, LIGHT_DAY), (55, LIGHT_DAY), (40, HEAVY_DAY))
    history += light(DAY - timedelta(days=2), {BENCH: ("90", [6, 6])})
    assert begins(history, "B")[:2] == (Action.RECALIBRATE_BREAK, D("67.5"))


def test_the_page_names_the_day_of_the_discomfort_that_holds_a_line() -> None:
    """Not the last workout with the exercise, where nothing was recorded."""
    hurt = DAY - timedelta(days=9)
    history = heavy_and_light(last=9)
    more = {BENCH: ("100", [7, 7, 7]), ROW: ("70", [9, 9, 9])}
    history += workout(hurt, more, discomfort={BENCH: 4}, label="-hurt")
    after = {BENCH: ("75", [11, 11, 11]), "leg-press": ("150", [10, 9, 9])}
    history += workout(DAY - timedelta(days=2), after, discomfort={BENCH: 1}, label="-after")

    def shown(entries: list[SetObservation], label: str, **modules) -> list[tuple]:
        item = propose(
            modules or HEAVY_LIGHT, entries, label, known_on=DAY - timedelta(days=40)
        ).items[0]
        held = item.item.candidate.recommendation.action == Action.HOLD_DISCOMFORT
        reasons = [entry.values for entry in item.item.reasons if entry.code == "plan_discomfort"]
        return [held, *((entry["discomfort"], entry["days_since"]) for entry in reasons)]

    assert shown(history, "A") == [True, (4, 9)]
    assert shown(history, "B") == [False]
    # Discomfort in the last workout of all is named as well, after the one that holds the line.
    last = {BENCH: ("75", [12, 12, 12]), "leg-press": ("150", [10, 9, 9])}
    history += workout(DAY - timedelta(days=1), last, discomfort={BENCH: 2}, label="-last")
    assert shown(history, "A") == [True, (4, 9), (2, 1)]
    assert shown(history, "B") == [True, (2, 1)]
    # In one module too, when a lighter session without discomfort came later.
    alone = bench_days((12, HEAVY_DAY)) + bench_days((5, HEAVY_DAY), discomfort={BENCH: 3})
    alone += light(DAY - timedelta(days=2), {BENCH: ("90", [6, 6])})
    assert shown(alone, "A", A=[line(BENCH, 3, "5-8")]) == [True, (3, 5)]


def test_a_discomfort_in_the_other_module_holds_a_line_that_has_no_session_yet() -> None:
    """The newest day of the exercise counts until the line has a day of its own (DECISIONS 115)."""
    entry = {BENCH: ("75", [11, 11, 11]), "leg-press": ("150", [9, 9, 9])}
    light_day = workout(DAY - timedelta(days=5), entry, discomfort={BENCH: 3}, label="-plan")
    before = bench_days((19, HEAVY_DAY), (12, HEAVY_DAY))
    own = workout(
        DAY - timedelta(days=8), {BENCH: ("100", [6, 6, 6]), ROW: ("70", [9, 9, 9])}, label="-own"
    )
    for history, action in (
        ([*before, *light_day], Action.HOLD_DISCOMFORT),
        ([*before, *own, *light_day], Action.INCREASE_REPS),
    ):
        item = propose(HEAVY_LIGHT, history, "A", known_on=DAY - timedelta(days=10)).items[0]
        found = item.item.candidate
        assert (found.recommendation.action, found.load_kg) == (action, 100)
        assert values(item, "plan_discomfort")["days_since"] == 5


@pytest.mark.parametrize("off", [15, 20, 28, 29, 40])
def test_a_lighter_week_hides_no_break_of_a_plan_with_a_heavy_and_a_light_line(off: int) -> None:
    """Four heavy sets and two light ones: the lighter heavy day has the usual number of both."""
    modules = {
        "A": [line(BENCH, 4, "5-8"), line(ROW, 3)],
        "B": [line(BENCH, 2, "10-12"), line("leg-press", 3)],
    }
    heavy = {BENCH: ("100", [8, 8, 8, 8]), ROW: ("70", [9, 9, 9])}
    light_one = {BENCH: ("75", [11, 11]), "leg-press": ("150", [9, 9, 9])}
    history = []
    for back, entry in ((10, heavy), (7, light_one), (3, heavy), (0, light_one)):
        history += workout(DAY - timedelta(days=3 + off + back), entry)
    history += light(DAY - timedelta(days=3), {BENCH: ("90", [6, 6]), ROW: ("62.5", [9, 9])})
    loads = {
        label: propose(modules, history, label, known_on=DAY - timedelta(days=90))
        .items[0]
        .item.candidate.load_kg
        for label in "AB"
    }
    assert loads == ({"A": 100, "B": 75} if off <= 28 else {"A": 90, "B": D("67.5")})


def test_the_workout_is_lighter_after_two_sessions_of_zeros_and_says_why() -> None:
    history = bench_days((7, ("100", [0, 0, 0])), (3, ("100", [0, 0])))
    item = only(propose({"A": [line(BENCH, 3, "5-8")]}, history))
    assert item.item.candidate.load_kg == D("97.5")
    found = values(item, "v03_target")
    assert (found["zeros_from_kg"], found["zeros_to_kg"]) == (100, D("97.5"))


def test_the_rhythm_of_a_line_that_begins_is_that_of_the_exercise() -> None:
    # A week and then more than six between the days: 45 days are no break here, only a gap.
    history = bench_days((81, LIGHT_DAY), (74, LIGHT_DAY), (29, HEAVY_DAY))
    assert begins(history, "B") == (Action.HOLD_AFTER_GAP, 75, 12, 74)
    # Every week, and 29 days are a break.
    history = bench_days((43, LIGHT_DAY), (36, LIGHT_DAY), (29, HEAVY_DAY))
    assert begins(history, "B")[0] == Action.RECALIBRATE_BREAK


def test_a_line_with_a_session_of_its_own_goes_on_from_it() -> None:
    # A light day with too few repetitions was the module of the light line, so it is its history.
    history = bench_days((30, HEAVY_DAY), (20, LIGHT_DAY))
    history += workout(
        DAY - timedelta(days=5), {BENCH: ("80", [9, 9, 9]), "leg-press": ("150", [9, 9, 9])}
    )
    assert begins(history, "B", known=10)[1:] == (80, 10, 5)
    assert begins(history, "A", known=10)[3] == 30


def test_a_heavy_day_of_the_plan_begins_the_light_line_only_with_its_repetitions() -> None:
    def after(reps: list[int], light_range: str) -> int:
        modules = HEAVY_LIGHT | {"B": [line(BENCH, 3, light_range), line("leg-press", 3)]}
        history = bench_days((30, HEAVY_DAY), (20, ("75", [12, 12, 12])))
        history += workout(DAY - timedelta(days=5), {BENCH: ("95", reps), ROW: ("70", [9, 9, 9])})
        return begins(history, "B", modules, known=10)[3]

    # Ten repetitions are no result of 5 to 8, but one of 10 to 12.
    assert after([10, 10, 10], "10-12") == 5
    assert after([7, 7, 7], "10-12") == 20
    # Eight are in both ranges. They were done on the heavy day, so they stay there.
    assert after([8, 8, 8], "8-12") == 20


def test_a_lighter_week_begins_no_line_while_there_is_an_ordinary_day() -> None:
    history = bench_days((20, HEAVY_DAY), (12, LIGHT_DAY), (9, HEAVY_DAY))
    assert begins([*history, *light(DAY - timedelta(days=4), {BENCH: LIGHT_DAY})], "B")[3] == 12
    # Also when it is the first one of all.
    first = light(DAY - timedelta(days=40), {BENCH: ("60", [11, 11])})
    assert begins([*first, *bench_days((9, HEAVY_DAY), (5, HEAVY_DAY))], "B")[3] == 5


def test_without_a_day_that_fits_the_last_one_decides_also_one_of_the_other_line() -> None:
    # The heavy line was trained every week since the plan was made. That is no break of the exercise.
    history = bench_days((50, HEAVY_DAY))
    for back in (18, 11, 4):
        entry = {BENCH: ("105", [5, 5, 5]), ROW: ("70", [9, 9, 9])}
        history += workout(DAY - timedelta(days=back), entry, label="-plan")
    assert begins(history, "B", known=40) == (Action.RECALIBRATE, D("82.5"), 10, 4)
    # The line that was trained goes on from its own last day.
    assert begins(history, "A", known=40) == (Action.INCREASE_REPS, 105, 6, 4)


def test_one_set_below_the_range_is_no_reason_to_work_the_load_out_again() -> None:
    modules = HEAVY_LIGHT | {"B": [line(BENCH, 3, "9-12"), line("leg-press", 3)]}
    history = bench_days((14, LIGHT_DAY), (7, ("100", [9, 9, 8])), (3, HEAVY_DAY))
    assert begins(history, "B", modules) == (Action.INCREASE_REPS, 100, 9, 7)
    # As the only session it is worked out again, like every single one with a set below.
    history = bench_days((7, ("100", [9, 9, 8])), (3, ("120", [5, 5, 5])))
    assert begins(history, "B", modules)[1:] == (D("92.5"), 9, 7)


RAISE = "dumbbell-lateral-raise"
PAIRS = DeviceProfile(
    equipment_type=EquipmentType.DUMBBELL, available_loads_kg=(D(2), D(3), D(4), D(5))
)


def raises(ranges: Iterable[str], *days: tuple[int, str, int]) -> PlannedItem:
    """The first module of a new plan with a lateral raise, after days with these small dumbbells."""
    history = [
        replace(item, key=replace(item.key, equipment_id="pairs"))
        for back, load, reps in days
        for item in workout(DAY - timedelta(days=back), {RAISE: (load, [reps] * 3)})
    ]
    modules = {
        label: [line(RAISE, 3, bounds)] for label, bounds in zip("ABC", ranges, strict=False)
    }
    return propose(modules, history, "A", devices={"pairs": PAIRS}).items[0]


def test_repetitions_that_ast_asked_for_above_the_range_go_on_in_a_new_plan() -> None:
    """While a very large step waits, the last days are above every range of the plan."""
    asked = [(35, "3", 10), (28, "3", 11), (21, "3", 12), (14, "3", 13), (7, "3", 14)]
    # 3 kg x 14, seven days ago, whether the plan has the exercise once or twice.
    for ranges in (["8-10"], ["8-10", "5-8"]):
        found = raises(ranges, *asked)
        assert (found.item.candidate.load_kg, found.item.candidate.target_reps) == (3, 15)
        assert codes(found) == ["v03_target"]
    # Another load is a day of the other kind. The line goes on from before it, and says so.
    found = raises(["8-10", "3-5"], *asked, (3, "5", 4))
    assert (found.item.candidate.load_kg, found.item.candidate.target_reps) == (3, 15)
    assert values(found, "plan_line_start") == {
        "performed_on": (DAY - timedelta(days=7)).isoformat()
    }
    # More repetitions with a small step ahead belong to the other line.
    found = raises(["3-5", "8-10"], (10, "5", 4), (3, "5", 9))
    assert values(found, "plan_line_start") == {
        "performed_on": (DAY - timedelta(days=10)).isoformat()
    }


def test_the_second_session_says_when_a_far_step_comes() -> None:
    for reps, load, needed in ((16, 3, 17), (17, 4, None)):
        found = raises(["8-10"], (4, "3", reps))
        assert found.item.candidate.load_kg == load
        said = values(found, "plan_second_session")
        assert (said["days_since"], said.get("far_repetitions")) == (4, needed)


def test_the_first_day_of_a_line_that_does_what_the_page_asked_for_raises_the_load() -> None:
    # The light day begins the heavy line, whose page says 15. Fifteen are done on its first day.
    ranges = ["5-8", "12-15"]
    said = values(raises(ranges, (7, "3", 14)), "plan_second_session")
    assert said["far_repetitions"] == 15
    found = raises(ranges, (3, "3", 15)).item.candidate
    assert (found.load_kg, found.target_reps) == (4, 5)


def test_a_time_off_that_is_over_makes_no_line_lighter() -> None:
    # Five weeks off, then nine weeks of heavy days. The light line begins from before them.
    before = [(100, LIGHT_DAY), (97, HEAVY_DAY)]
    back = [(back, HEAVY_DAY) for back in range(59, 0, -7)]
    assert begins(bench_days(*[(day - 12, what) for day, what in before], *back), "B")[:2] == (
        Action.INCREASE_REPS,
        75,
    )


@pytest.mark.parametrize("order", ["AB", "ABAB"])
def test_a_repeated_round_does_not_make_a_time_off_longer(order: str) -> None:
    # Three light days since six weeks off: the heavy line goes on, also when A, B stands twice.
    history = bench_days((60, LIGHT_DAY), (57, HEAVY_DAY), *[(n, LIGHT_DAY) for n in (15, 10, 5)])
    found = propose(HEAVY_LIGHT, history, "A", known_on=DAY, order=order).items[0].item.candidate
    assert found.recommendation is not None
    assert found.recommendation.action != Action.RECALIBRATE_BREAK and found.load_kg == 100


FOUR_KINDS = {
    "A": ("5-8", ("100", [6, 6, 6]), ROW),
    "B": ("10-12", ("75", [11, 11, 11]), "leg-press"),
    "C": ("15-18", ("60", [16, 16, 16]), DEADLIFT),
    "D": ("3-4", ("110", [3, 3, 3]), SQUAT),
}


@pytest.mark.parametrize("order", ["ABC", "ABAC", "ABCD", "ABCDABCD"])
def test_every_line_starts_lighter_once_after_a_time_off(order: str) -> None:
    modules = {
        label: [line(BENCH, 3, FOUR_KINDS[label][0]), line(FOUR_KINDS[label][2], 3)]
        for label in sorted(set(order))
    }

    def done(label: str, day: date) -> list[SetObservation]:
        _, bench, beside = FOUR_KINDS[label]
        return workout(day, {BENCH: bench, beside: ("50", [9, 9, 9])}, label="-plan")

    start = DAY - timedelta(days=130)
    history, day = [], start
    for label in order * 2:
        day += timedelta(days=3)
        history += done(label, day)
    day += timedelta(days=60)
    begun: set[str] = set()
    for label in order:
        found = propose(modules, history, label, known_on=start, as_of=day, order=order)
        recommendation = found.items[0].item.candidate.recommendation
        assert recommendation is not None
        restarts = recommendation.action == Action.RECALIBRATE_BREAK
        assert restarts == (label not in begun), (label, len(begun))
        begun.add(label)
        history += done(label, day)
        day += timedelta(days=3)


def test_the_same_modules_on_a_coarse_stack_need_the_answer_which_one_it_was() -> None:
    """The limit of DECISIONS 108: beside equal exercises only the result tells the lines apart.

    On a stack both lines come to the same load. A result between their repetitions then belongs to no
    line and changes nothing, so both stop. With an answer, or an accepted proposal, they go on.
    """
    modules = {
        "A": [line(RAISE, 3, "8-10"), line(ROW, 3, "8-10")],
        "B": [line(RAISE, 3, "12-15"), line(ROW, 3, "12-15")],
    }
    stack = DeviceProfile(
        equipment_type=EquipmentType.MACHINE, available_loads_kg=(D(5), D(10), D(15), D(20))
    )

    def aims(*, answered: bool) -> dict[str, list[tuple]]:
        history: list[SetObservation] = []
        answers: dict[str, str] = {}
        found: dict[str, list[tuple]] = {"A": [], "B": []}

        def add(label: str, day: date, load: D, reps: int) -> None:
            entry = {RAISE: (str(load), [reps] * 3), ROW: (str(load), [reps] * 3)}
            sets = workout(day, entry)
            history.extend(
                replace(item, key=replace(item.key, equipment_id="stack")) for item in sets
            )
            if answered:
                answers[sets[0].workout_id] = label

        start = DAY - timedelta(days=40)
        add("A", start, D(10), 10)
        add("B", start + timedelta(days=3), D(10), 12)
        for number in range(12):
            label, day = "AB"[number % 2], start + timedelta(days=6 + 3 * number)
            item = propose(
                modules,
                history,
                label,
                known_on=start - timedelta(days=1),
                as_of=day,
                answers=answers,
                devices={"stack": stack},
            ).items[0]
            candidate = item.item.candidate
            found[label].append((candidate.load_kg, candidate.target_reps))
            add(label, day, candidate.load_kg, candidate.target_reps)
        return found

    assert {len(set(line_aims)) for line_aims in aims(answered=False).values()} == {1}
    assert {len(set(line_aims)) for line_aims in aims(answered=True).values()} == {6}


def test_a_new_plan_with_the_exercise_once_begins_from_the_last_day() -> None:
    history = bench_days((10, LIGHT_DAY), (7, LIGHT_DAY), (3, HEAVY_DAY))
    for modules in (
        {"A": [line(BENCH, 3, "10-12"), line(ROW, 3)]},
        {"A": [line(BENCH, 3, "10-12")], "B": [line(BENCH, 3, "10-12"), line(ROW, 3)]},
    ):
        assert begins(history, "A", modules)[3] == 3


# A lighter week (DECISIONS 105): the target after it is the one from before it.


def light(day: date, entries: dict[str, tuple[str | None, list[int]]]) -> list[SetObservation]:
    return [replace(item, lighter=True) for item in workout(day, entries, label="-light")]


def test_a_changed_range_is_still_a_change_after_a_lighter_week() -> None:
    # Seven repetitions at 80 kg in the usual range of 5 to 8. The plan asks for 8 to 10, and only
    # this change is a reason to work the load out again: seven are not far below the new range.
    history = [
        item
        for number in range(3)
        for item in workout(DAY - timedelta(days=4 + 7 * number), {BENCH: ("80", [7, 7, 7])})
    ]
    modules, after = {"A": [line(BENCH, 3, "8-10")]}, DAY + timedelta(days=7)
    before = only(propose(modules, history, as_of=after)).item.candidate
    assert before.recommendation is not None
    assert before.recommendation.action == Action.RECALIBRATE
    # The lighter session already has the range of the plan. It does not hide the change.
    done = light(DAY + timedelta(days=1), {BENCH: ("67.5", [8, 8])})
    found = only(propose(modules, history + done, as_of=after)).item.candidate
    assert found.recommendation is not None
    assert found.recommendation.action == Action.RECALIBRATE
    assert (found.load_kg, found.target_reps) == (before.load_kg, before.target_reps)
    # An ordinary session in the new range ends the change, as always.
    ordinary = workout(DAY + timedelta(days=1), {BENCH: ("75", [8, 8, 8])})
    later = only(propose(modules, history + ordinary, as_of=after)).item.candidate
    assert (later.load_kg, later.target_reps) == (75, 9)


def test_a_first_light_session_in_a_module_is_no_result_beside_an_ordinary_one() -> None:
    modules = {
        "A": [line(BENCH, 4, "4-6"), line(ROW, 3)],
        "B": [line(BENCH, 3, "10-15"), line(SQUAT)],
    }
    known, after = DAY - timedelta(days=60), DAY + timedelta(days=7)
    history = [
        item
        for number in range(2)
        for item in workout(
            DAY - timedelta(days=7 * number), {BENCH: ("90", [5, 5, 5]), ROW: ("50", [10])}
        )
    ]
    before = propose(modules, history, "B", known_on=known, as_of=after).items[0].item.candidate
    done = light(DAY + timedelta(days=2), {BENCH: ("55", [10, 10]), SQUAT: ("80", [6, 6])})
    found = propose(modules, history + done, "B", known_on=known, as_of=after)
    candidate = found.items[0].item.candidate
    assert (candidate.load_kg, candidate.target_reps) == (before.load_kg, before.target_reps)
    # When nothing else was ever logged, the light session is the beginning.
    alone = propose(modules, done, "B", known_on=known, as_of=after).items[0].item.candidate
    assert alone.recommendation is not None and len(alone.recommendation.sessions) == 1


def test_more_sets_and_a_heavier_range_in_the_plan_make_no_ordinary_workout_of_a_lighter_one() -> (
    None
):
    # Three sets of 14 at 80 kg so far. The plan asks for five sets of 4 to 6, so the load rises.
    history = [
        item
        for number in range(3)
        for item in workout(DAY - timedelta(days=4 + 7 * number), {BENCH: ("80", [14, 14, 14])})
    ]
    modules, after = {"A": [line(BENCH, 5, "4-6")]}, DAY + timedelta(days=7)
    before = only(propose(modules, history, as_of=after)).item.candidate
    now = only(propose(modules, history, as_of=DAY + timedelta(days=1))).item.candidate
    target = lighter_target(now, LighterShares(load_percent=90, sets_percent=60)).candidate
    # Above the last load, so with fewer sets than usual.
    assert target.load_kg is not None and target.load_kg > 80
    assert (now.sets, target.sets) == (5, 2)
    done = light(
        DAY + timedelta(days=1), {BENCH: (str(target.load_kg), [target.target_reps] * target.sets)}
    )
    found = only(propose(modules, history + done, as_of=after)).item.candidate
    assert (found.load_kg, found.target_reps) == (before.load_kg, before.target_reps)
    # Done with the usual number of sets it is a heavier workout, and the load goes on from it.
    more = light(DAY + timedelta(days=1), {BENCH: (str(target.load_kg), [5, 5, 5])})
    found = only(propose(modules, history + more, as_of=after)).item.candidate
    assert (found.load_kg, found.target_reps) == (target.load_kg, 6)


# A line with only a muscle.


def test_a_muscle_gets_an_own_exercise_first_and_another_one_in_another_module() -> None:
    modules = {
        "A": [line(BENCH), line("*back", 3), line("*back", 2)],
        "B": [line("*back", 3), line("*shoulders")],
    }
    history = upper_history()
    first = propose(modules, history, "A")
    back = [name(item) for item in first.items[1:]]
    assert back[0] == ROW and len(set(back)) == 2
    assert values(first.items[1], "plan_muscle_chosen") == {"muscle": "back"}
    second = propose(modules, history, "B")
    assert name(second.items[0]) not in back
    assert name(second.items[1]) == PRESS
    # It is the same every time, whatever module is asked for first.
    assert [name(item) for item in propose(modules, history, "A").items[1:]] == back


def test_an_exercise_named_anywhere_in_the_plan_is_left_to_its_line() -> None:
    modules = {"A": [line("*back")], "B": [line(ROW)]}
    assert name(only(propose(modules, upper_history(), "A"))) != ROW


def test_an_own_exercise_of_another_module_goes_before_one_that_was_never_done() -> None:
    history = [
        item
        for back in (4, 9)
        for item in workout(
            DAY - timedelta(days=back),
            {DEADLIFT: ("100", [5, 5]), "dumbbell-hammer-curl": ("14", [10, 10])},
            label="-own",
        )
    ]
    modules = {
        "A": [line(DEADLIFT), line("dumbbell-hammer-curl")],
        "B": [line("*lower_back"), line("*forearms"), line("*abdominals")],
        "C": [line("*abdominals")],
    }
    found = [name(item) for item in propose(modules, history, "B").items]
    # The library has a back extension and wrist curls, but the owner never did them.
    assert found == [DEADLIFT, "dumbbell-hammer-curl", "hanging-knee-raise"]
    # The same basic exercise in two modules, not one from the rest of the catalog.
    assert name(only(propose(modules, history, "C"))) == "hanging-knee-raise"


def test_a_muscle_line_keeps_what_was_trained_there() -> None:
    modules = {"A": [line(BENCH), line("*shoulders", 3)]}
    before = DAY - timedelta(days=10)
    trained = workout(
        DAY - timedelta(days=5),
        {BENCH: ("80", [6, 6]), "dumbbell-lateral-raise": ("10", [12, 12])},
        label="-module",
    )
    history = [*upper_history(end=DAY - timedelta(days=12)), *trained]
    item = propose(modules, history, known_on=before).items[1]
    assert name(item) == "dumbbell-lateral-raise" and "plan_muscle_kept" in codes(item)
    # A swap for that one workout left the line as it was (decision 6).
    pair = (trained[0].workout_id, starter_id("dumbbell-lateral-raise"))
    item = propose(modules, history, known_on=before, swapped={pair: starter_id(PRESS)}).items[1]
    assert name(item) == PRESS and "plan_muscle_kept" in codes(item)


def test_every_muscle_of_a_plan_has_an_exercise_in_the_library() -> None:
    found = {
        muscle: propose({"A": [line(f"*{muscle.value}", 3, "8-12")]}).items for muscle in PlanMuscle
    }
    assert all(item.item.candidate.load_kg is None for items in found.values() for item in items)
    assert all(found.values())
    # Since version 2 of the catalog also these have an exercise of their own.
    small = (PlanMuscle.FOREARMS, PlanMuscle.LOWER_BACK, PlanMuscle.ADDUCTORS)
    assert [name(found[muscle][0]) for muscle in small] == [
        "ez-bar-reverse-curl",
        "back-extension",
        "machine-hip-adduction",
    ]


def test_an_own_exercise_goes_before_a_new_one_for_a_small_muscle() -> None:
    history = [
        item
        for back in (4, 9)
        for item in workout(DAY - timedelta(days=back), {DEADLIFT: ("100", [5, 5])}, label="-own")
    ]
    [item] = propose({"A": [line("*lower_back", 3, "8-12")]}, history).items
    assert name(item) == DEADLIFT and item.item.candidate.load_kg is not None


def test_a_muscle_without_any_exercise_is_said_and_the_rest_stays() -> None:
    few = [item for item in CATALOG if item.exercise_id == starter_id(BENCH)]
    found = propose({"A": [line(BENCH), line("*calves")]}, catalog=few)
    assert [name(item) for item in found.items] == [BENCH]
    assert [entry.code for entry in found.proposal.notes] == ["plan_muscle_empty", "no_substitute"]
    assert found.proposal.notes[0].values == {"muscle": "calves"}


# Substitutes, "Busy" and a gym.


def test_the_substitutes_have_their_own_loads_and_a_known_one_first() -> None:
    history = [*upper_history()]
    for number in range(3):
        day = DAY - timedelta(days=4 + 5 * number)
        history += workout(day, {"leg-press": ("180", [10, 10])}, label="-legs")
    item = only(propose({"A": [line(SQUAT, 4, "5-8")]}, history))
    assert others(item)[0] == "leg-press" and len(others(item)) == 2
    press = item.item.substitutes[0].candidate
    assert press.load_kg is not None and (press.sets, press.rep_low) == (4, 5)
    assert item.item.substitutes[1].candidate.load_kg is None


def test_busy_goes_through_the_substitutes_and_comes_back() -> None:
    modules = {"A": [line(SQUAT, 4, "5-8"), line("leg-press", 3)]}
    planned = propose(modules, upper_history()).items[0]
    ring = [name(planned), *others(planned)]
    # Another line of the module already has the leg press.
    assert ring[0] == SQUAT and len(set(ring)) == 3 and "leg-press" not in ring
    for at, chosen in enumerate(ring):
        found = propose(modules, upper_history(), instead={0: chosen})
        item = found.items[0]
        assert [name(item), *others(item)] == [*ring[at:], *ring[:at]]
        assert name(found.items[1]) == "leg-press"
        assert ("plan_instead" in codes(item)) == (at > 0)
        if at:
            assert values(item, "plan_instead") == {
                "exercise_id": starter_id(SQUAT),
                "why": "swapped",
            }
        assert item.planned == starter_id(SQUAT)
        assert (item.item.candidate.sets, item.item.candidate.rep_low) == (4, 5)


def test_an_exercise_that_the_gym_lacks_is_replaced_for_this_workout() -> None:
    gym = Gym(gym_id="gym", equipment_types=frozenset({EquipmentType.DUMBBELL}))
    item = only(propose({"A": [line(BENCH, 4, "5-8")]}, upper_history(), gym=gym))
    assert item.item.candidate.exercise.equipment_type == EquipmentType.DUMBBELL
    assert values(item, "plan_instead") == {"exercise_id": starter_id(BENCH), "why": "gym"}
    assert BENCH not in others(item)
    # Nothing stands in for it: the plan stays, and the missing equipment is said.
    bare = Gym(gym_id="gym", equipment_types=frozenset({EquipmentType.BAND}))
    item = only(propose({"A": [line(BENCH, 4, "5-8")]}, upper_history(), gym=bare))
    assert (name(item), codes(item)[0]) == (BENCH, "plan_not_here")


def test_discomfort_moves_a_muscle_line_and_not_a_named_exercise() -> None:
    history = upper_history()
    history += workout(
        DAY - timedelta(days=2), {PRESS: ("40", [8, 8])}, discomfort={PRESS: 3}, label="-hurt"
    )
    named = only(propose({"A": [line(PRESS, 3)]}, history))
    assert name(named) == PRESS and codes(named)[0] == "plan_discomfort"
    before = DAY - timedelta(days=9)
    item = only(propose({"A": [line("*shoulders", 3)]}, history, known_on=before))
    assert item.planned == starter_id(PRESS) and name(item) != PRESS
    assert values(item, "plan_instead")["why"] == "discomfort"
    assert values(item, "plan_discomfort")["exercise_id"] == starter_id(PRESS)


def test_an_exercise_without_known_muscles_can_stand_in_a_plan() -> None:
    own = replace(CATALOG[0], exercise_id="own", muscles=(), movement_pattern=None)
    SLUGS.setdefault("own", "own")
    row = PlanLine(exercise_id="own", sets=3, rep_range=(8, 12))
    item = only(propose({"A": [row]}, catalog=[*CATALOG, own]))
    assert (item.item.exercise_id, item.item.candidate.main_region) == ("own", "")
    assert others(item) == [] and item.similar == ()


def test_the_rules_of_a_plan_keep_the_needs_and_drop_the_limits() -> None:
    assert RULES.version == "ast-own-plan-v4"
    assert dict(RULES.region_weights)["obliques"] == 0
    assert RULES.total_weight == pytest.approx(sum(w for _s, w in RULES.region_weights))
    assert own_plan_rules() is RULES
