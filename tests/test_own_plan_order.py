"""Which module a workout was and which one is next (rules ``ast-own-plan-v4``).

Pure rules on synthetic workouts. The cases are those of docs/plans/own-plan.md, section 3.
"""

from collections.abc import Sequence
from datetime import date, timedelta
from decimal import Decimal
from itertools import permutations

import pytest
from ast_app.analytics import MuscleShare
from ast_app.domain import MuscleRole, PlanMuscle
from ast_app.planning.own_plan import (
    AcceptedModule,
    DecidedBy,
    DoneWorkout,
    Likeness,
    PlanLine,
    PlanModule,
    PlanRevision,
    Progress,
    Verdict,
    follow,
    kept_exercises,
    match_lines,
    one_round,
    trained_as,
)

DAY = date(2026, 12, 1)
# Name: the main region, then the muscles. Two exercises of one main muscle can replace each other.
MAIN = {
    "bench": "chest",
    "incline": "chest",
    "row": "upper_back",
    "pulldown": "lats",
    "pull_up": "lats",
    "press": "shoulders",
    "raise": "shoulders",
    "pushdown": "triceps",
    "curl": "biceps",
    "squat": "quadriceps",
    "leg_press": "quadriceps",
    "hinge": "hamstrings",
    "calf": "calves",
}
LIKENESS = Likeness(
    muscles={
        name: (MuscleShare(region, MuscleRole.PRIMARY, Decimal(1)),)
        for name, region in MAIN.items()
    },
    primary={name: (region,) for name, region in MAIN.items()},
)


def module(label: str, *items: str) -> PlanModule:
    """Lines by name. A muscle is written with a star."""
    return PlanModule(
        label=label,
        lines=tuple(
            PlanLine(muscle=PlanMuscle(item[1:]))
            if item.startswith("*")
            else PlanLine(exercise_id=item)
            for item in items
        ),
    )


A = module("A", "bench", "row", "*shoulders", "*triceps")
B = module("B", "squat", "hinge", "calf")
C = module("C", "pull_up", "curl")
FULL_A = ("bench", "row", "raise", "pushdown")
FULL_B = ("squat", "hinge", "calf")
FULL_C = ("pull_up", "curl")


def revision(
    order: str = "ABC", modules: Sequence[PlanModule] = (A, B, C), number: int = 1, **values
) -> PlanRevision:
    return PlanRevision(number=number, places=tuple(order), modules=tuple(modules), **values)


def done(day: int, exercises: Sequence[str], name: str = "", entered: int = 0) -> DoneWorkout:
    return DoneWorkout(
        workout_id=name or f"w{day}",
        performed_on=DAY + timedelta(days=day),
        entered=f"{entered or day:03}",
        exercises=tuple(exercises),
    )


def went(*workouts: DoneWorkout, plan: Sequence[PlanRevision] | None = None, **values) -> Progress:
    return follow(plan or [revision()], workouts, LIKENESS, **values)


def labels(progress: Progress) -> list[str | None]:
    return [item.label for item in progress.workouts]


# The table of the plan: what happened, and what is next.


def test_a_plan_starts_with_its_first_place_or_the_chosen_one() -> None:
    assert went().next_label == "A"
    assert went(plan=[revision(first_place=1)]).next_label == "B"
    assert went().last_counted is went().question is went().not_counted is None


def test_a_missed_workout_changes_nothing_however_long_the_break() -> None:
    assert went(done(0, FULL_A)).next_label == "B"
    after_a_month = went(done(0, FULL_A), done(45, FULL_B))
    assert (after_a_month.next_label, after_a_month.skipped) == ("C", ())


def test_a_repeated_module_leaves_the_next_one() -> None:
    progress = went(done(0, FULL_A), done(2, FULL_A))
    assert (labels(progress), progress.next_label, progress.skipped) == (["A", "A"], "B", ())


def test_another_module_goes_on_from_there_and_names_the_skipped_one() -> None:
    progress = went(done(0, FULL_A), done(2, FULL_B), done(4, FULL_C))
    assert progress.next_label == "A"
    progress = went(
        done(0, FULL_A), done(2, FULL_B), done(4, FULL_C), done(6, FULL_A), done(8, FULL_C)
    )
    # C came instead of B, so A is next, and B was last done on the second day.
    assert progress.next_label == "A"
    [skipped] = progress.skipped
    assert (skipped.label, skipped.last_done) == ("B", DAY + timedelta(days=2))
    # When B is next anyway, or was trained since, nothing is said about it.
    more = [done(0, FULL_A), done(2, FULL_C), done(4, FULL_A)]
    assert (went(*more).next_label, went(*more).skipped) == ("B", ())
    assert went(*more, done(6, FULL_B)).skipped == ()


def test_a_skipped_module_is_named_until_it_is_trained() -> None:
    plan = [revision("ABCD", (A, B, C, module("D", "leg_press", "incline")))]
    full_d = ("leg_press", "incline")
    progress = went(done(0, FULL_A), done(2, FULL_C), plan=plan)
    assert (progress.next_label, [item.label for item in progress.skipped]) == ("D", ["B"])
    assert progress.skipped[0].last_done is None
    progress = went(done(0, FULL_A), done(2, FULL_C), done(4, full_d), plan=plan)
    assert (progress.next_label, [item.label for item in progress.skipped]) == ("A", ["B"])
    # The first workout can be any module.
    progress = went(done(0, FULL_C), plan=[revision()])
    assert (progress.next_label, [item.label for item in progress.skipped]) == ("A", ["B"])


@pytest.mark.parametrize(
    ("trained", "expected"),
    [
        # Two of four lines of A are half, one is not.
        (("bench", "row"), "B"),
        (("bench",), "A"),
        # Two of three lines of B, one of three.
        (("squat", "calf"), "C"),
        (("calf",), "A"),
        ((), "A"),
    ],
)
def test_a_broken_off_workout_counts_from_half_of_its_lines(
    trained: tuple[str, ...], expected: str
) -> None:
    progress = went(done(0, trained))
    assert progress.next_label == expected
    if progress.last_counted is None:
        assert labels(progress) == [None]
        found = progress.not_counted
        assert (found is not None) == bool(trained)
        if found is not None and found.fit is not None:
            assert found.fit.module.label in "AB"


def test_the_missing_lines_of_a_broken_off_workout_are_known() -> None:
    found = went(done(0, ("squat", "calf"))).last_counted
    assert found is not None and found.fit is not None
    assert [line.exercise_id for line in found.fit.missing] == ["hinge"]


def test_a_workout_entered_later_for_an_earlier_day_is_put_in_its_place() -> None:
    late = done(1, FULL_B, entered=99)
    progress = went(done(0, FULL_A), done(2, FULL_C), late)
    assert (labels(progress), progress.next_label) == (["A", "B", "C"], "A")
    assert progress.skipped == ()
    # Usually the next module stays: only the last counted workout decides.
    assert went(done(0, FULL_A), done(2, FULL_C)).next_label == "A"


def test_the_order_of_entering_workouts_does_not_matter() -> None:
    workouts = [done(0, FULL_A), done(2, FULL_B), done(3, ("row",)), done(5, FULL_C)]
    results = {
        (progress.next_label, tuple(labels(progress)), progress.skipped)
        for order in permutations(workouts)
        for progress in [went(*order)]
    }
    assert results == {("A", ("A", "B", None, "C"), ())}


def test_two_workouts_of_one_day_count_as_they_were_entered() -> None:
    progress = went(done(0, FULL_B, "second", entered=2), done(0, FULL_A, "first", entered=1))
    assert (labels(progress), progress.next_label) == (["A", "B"], "C")


def test_a_workout_outside_the_plan_leaves_the_next_module() -> None:
    progress = went(done(0, FULL_A), done(2, ("run",)))
    assert (labels(progress), progress.next_label) == (["A", None], "B")
    # Nothing of it is in the plan, so nothing can be offered to count.
    assert progress.not_counted is None


def test_a_deleted_or_edited_workout_is_worked_out_again() -> None:
    first, second = done(0, FULL_A), done(2, FULL_B)
    assert went(first, second).next_label == "C"
    assert went(first).next_label == "B"
    # Another date or other exercises count at once.
    assert went(first, done(2, FULL_C)).next_label == "A"
    assert went(done(4, FULL_A), second).next_label == "B"


# Recognizing a module.


def test_a_substitute_and_any_exercise_of_a_muscle_count() -> None:
    # Incline for bench, pulldown for no line, press and pushdown for the muscles.
    found = went(done(0, ("incline", "press", "pushdown"))).last_counted
    assert found is not None and found.fit is not None
    assert dict(found.fit.trained) == {0: "incline", 2: "press", 3: "pushdown"}


def test_one_exercise_stands_for_one_line() -> None:
    lines = module("A", "bench", "*chest").lines
    assert match_lines(lines, ("bench",), LIKENESS) == {0: "bench"}
    assert match_lines(lines, ("incline",), LIKENESS) == {0: "incline"}
    # The named line keeps its exercise, whatever comes first in the workout.
    assert match_lines(lines, ("incline", "bench"), LIKENESS) == {0: "bench", 1: "incline"}
    # A muscle line gives way when another line needs its exercise.
    lines = module("A", "*back", "*lats").lines
    assert match_lines(lines, ("pulldown", "row"), LIKENESS) == {0: "row", 1: "pulldown"}


def test_an_exercise_of_one_module_is_no_similar_one_in_another() -> None:
    """The exact exercise goes before a similar one, also when its own module does not count."""
    first, second = module("A", "bench", "squat"), module("B", "leg_press", "hinge", "calf")
    plan = [revision("AB", (first, second))]
    progress = went(done(0, ("leg_press",)), plan=plan)
    # One of three lines of B is below half, and nothing of A was trained.
    assert (labels(progress), progress.next_label) == ([None], "A")
    assert progress.not_counted is not None and progress.not_counted.fit is not None
    assert (progress.not_counted.fit.module.label, len(progress.not_counted.fit.trained)) == (
        "B",
        1,
    )
    # An exercise that the plan does not name still counts as a similar one.
    assert labels(went(done(0, ("incline",)), plan=plan)) == ["A"]
    # One that both modules name counts in both, and there is no other module to go to.
    both = [revision("AB", (first, module("B", "squat", "hinge", "calf")))]
    assert labels(went(done(0, ("squat",)), plan=both)) == ["A"]
    # The rule looks at the revision of the workout, not at the present one.
    later = [
        revision("AB", (first, module("B", "hinge", "calf", "row"))),
        changed("AB", 1, plan[0].modules),
    ]
    assert labels(went(done(0, ("leg_press",)), plan=later)) == ["A"]


def test_for_a_muscle_it_counts_only_beside_an_exercise_of_the_module() -> None:
    plan = [
        revision("AB", (module("A", "squat", "*back"), module("B", "pull_up", "curl", "raise")))
    ]
    # Pull-ups alone belong to B. After squats they are the exercise for the back.
    assert labels(went(done(0, ("pull_up",)), plan=plan)) == [None]
    found = went(done(0, ("pull_up", "squat")), plan=plan).last_counted
    assert found is not None and found.fit is not None
    assert (found.label, dict(found.fit.trained)) == ("A", {0: "squat", 1: "pull_up"})
    # One of its own comes first, whatever the order of the workout.
    lines = module("A", "*back").lines
    assert match_lines(lines, ("pull_up", "row"), LIKENESS, elsewhere={"pull_up"}) == {0: "row"}
    assert match_lines(lines, ("pull_up",), LIKENESS, elsewhere={"pull_up"}) == {}


def test_what_an_accepted_proposal_had_counts_for_its_line() -> None:
    first, second = module("A", "bench", "squat"), module("B", "leg_press", "hinge", "calf")
    plan = [revision("AB", (first, second))]
    accepted = {
        "w0": AcceptedModule(label="A", chosen=(("bench", "bench"), ("squat", "leg_press")))
    }
    progress = went(done(0, ("bench", "leg_press")), plan=plan, accepted=accepted)
    [found] = progress.workouts
    assert found.fit is not None
    assert (found.label, dict(found.fit.trained), found.fit.missing) == (
        "A",
        {0: "bench", 1: "leg_press"},
        (),
    )
    # Only in the module of the proposal, only for its line, and not when the planned one was done.
    assert labels(went(done(0, ("leg_press",)), plan=plan, accepted=accepted)) == ["A"]
    other = {"w0": AcceptedModule(label="B", chosen=accepted["w0"].chosen)}
    assert labels(went(done(0, ("leg_press",)), plan=plan, accepted=other)) == [None]
    exact = went(done(0, ("leg_press", "squat")), plan=plan, accepted=accepted).workouts[0].fit
    assert exact is not None and dict(exact.trained) == {1: "squat"}
    # Two lines of one muscle keep their choices apart, also after the plan was changed.
    lines = AcceptedModule(
        label="A", chosen=(("back", "row"), ("back", "pull_up"), ("chest", "bench"))
    )
    assert lines.lines_of(module("A", "*chest", "*back", "curl", "*back")) == {
        0: "bench",
        1: "row",
        3: "pull_up",
    }


def test_the_closer_module_wins_and_the_expected_one_does_not() -> None:
    wide = module("D", "bench", "row", "*shoulders", "*triceps", "curl")
    plan = [revision("AD", (A, wide))]
    # All of both are trained: D explains more of the workout.
    assert labels(went(done(0, (*FULL_A, "curl")), plan=plan)) == ["D"]
    # As many lines of both: the one with the exercises as written.
    plan = [revision("AD", (module("A", "bench", "row"), module("D", "incline", "row")))]
    assert labels(went(done(0, ("incline", "row")), plan=plan)) == ["D"]
    assert labels(went(done(0, ("bench", "row")), done(2, ("bench", "row")), plan=plan)) == [
        "A",
        "A",
    ]


# Two modules that fit equally (decision 4).

TWINS = [
    revision("ADC", (module("A", "bench", "row"), module("D", "bench", "pulldown"), C)),
]


def test_equal_modules_are_asked_about_and_never_guessed() -> None:
    progress = went(done(0, ("bench",)), plan=TWINS)
    asked = progress.question
    assert asked is not None
    assert (asked.verdict, asked.choices, asked.label) == (Verdict.UNCLEAR, ("A", "D"), None)
    # Until the answer the order stays where it is, although A was expected.
    assert (progress.next_label, progress.last_counted, progress.not_counted) == ("A", None, None)

    answered = went(done(0, ("bench",)), plan=TWINS, marks={"w0": "D"})
    assert (labels(answered), answered.next_label, answered.question) == (["D"], "C", None)
    assert answered.workouts[0].decided_by == DecidedBy.OWNER
    # A later workout that counts makes the question pointless.
    assert went(done(0, ("bench",)), done(2, FULL_C), plan=TWINS).question is None


def test_an_accepted_proposal_answers_the_question_and_nothing_else() -> None:
    accepted = {"w0": AcceptedModule(label="D")}
    progress = went(done(0, ("bench",)), plan=TWINS, accepted=accepted)
    assert (labels(progress), progress.workouts[0].decided_by) == (["D"], DecidedBy.PROPOSAL)
    # One module fits better, so the content decides, and an accepted C is no answer at all.
    clear = went(done(0, ("bench", "row")), plan=TWINS, accepted=accepted)
    assert (labels(clear), clear.workouts[0].decided_by) == (["A"], DecidedBy.CONTENT)
    other = {"w0": AcceptedModule(label="C")}
    assert went(done(0, ("bench",)), plan=TWINS, accepted=other).question is not None


def test_a_correction_stays_and_can_take_a_workout_out() -> None:
    workouts = [done(0, FULL_A), done(2, ("calf",))]
    assert went(*workouts).next_label == "B"
    # "Count it as done", below half.
    assert went(*workouts, marks={"w2": "B"}).next_label == "C"
    assert went(*workouts, marks={"w0": None}).next_label == "A"
    out = went(*workouts, marks={"w2": None})
    assert (out.workouts[1].decided_by, out.not_counted) == (DecidedBy.OWNER, None)
    # A label that the plan does not have says nothing, and a deleted workout takes its mark along.
    assert labels(went(*workouts, marks={"w0": "X", "gone": "C"})) == ["A", None]


# Changing the plan.


def changed(order: str, day: int, modules: Sequence[PlanModule] = (A, B, C), **values):
    known = DAY + timedelta(days=day)
    known_workouts = frozenset({f"w{day}"})
    return revision(
        order, modules, number=2, known_on=known, known_workouts=known_workouts, **values
    )


def test_workouts_from_before_the_plan_do_not_count_but_say_when_a_module_was_done() -> None:
    plan = [revision(known_on=DAY + timedelta(days=4), known_workouts=frozenset({"w4"}))]
    before = [done(0, FULL_B), done(2, FULL_A), done(4, FULL_C)]
    progress = went(*before, plan=plan)
    assert (progress.workouts, progress.next_label) == ((), "A")
    assert progress.last_done == {
        "A": DAY + timedelta(days=2),
        "B": DAY,
        "C": DAY + timedelta(days=4),
    }
    # A second workout of the last known day is new.
    assert labels(went(*before, done(4, FULL_A, "new"), plan=plan)) == ["A"]
    # One entered later for a day before the plan stays before it.
    assert went(*before, done(3, FULL_A, entered=99), plan=plan).workouts == ()


def test_a_change_keeps_the_next_module() -> None:
    workouts = [done(0, FULL_A)]
    for order, expected in (("ACB", "B"), ("CBA", "B"), ("AC", "C"), ("CA", "C"), ("A", "A")):
        progress = went(*workouts, plan=[revision(), changed(order, 0)])
        assert progress.next_label == expected, order
    # It goes on from there in the new order.
    progress = went(*workouts, done(2, FULL_B), plan=[revision(), changed("CBA", 0)])
    assert progress.next_label == "A"


def test_the_owner_can_put_the_next_workout_anywhere() -> None:
    plan = [revision(), changed("ABC", 0, first_place=2)]
    assert went(done(0, FULL_A), plan=plan).next_label == "C"
    # A was the last one, so training it again is a repetition and C stays.
    assert went(done(0, FULL_A), done(2, FULL_A), plan=plan).next_label == "C"


def test_a_round_with_one_module_twice_keeps_its_place() -> None:
    plan = [revision("ABAC")]
    for trained, expected in (
        ([FULL_A], "B"),
        ([FULL_A, FULL_B], "A"),
        ([FULL_A, FULL_B, FULL_A], "C"),
        ([FULL_A, FULL_B, FULL_A, FULL_C], "A"),
        ([FULL_A, FULL_B, FULL_C], "A"),
    ):
        workouts = [done(day, exercises) for day, exercises in enumerate(trained)]
        assert went(*workouts, plan=plan).next_label == expected
    # The third workout was the second A, and a change that keeps the order keeps it.
    workouts = [done(day, exercises) for day, exercises in enumerate([FULL_A, FULL_B])]
    progress = went(*workouts, plan=[plan[0], changed("ABAC", 1)])
    assert (progress.next_place, progress.next_label) == (2, "A")


def test_a_workout_deleted_or_corrected_after_a_change_still_counts_right() -> None:
    """The revision keeps no place of its own, so nothing it holds can become wrong."""
    plan = [revision(), changed("ACB", 2)]
    first, second = done(0, FULL_A), done(2, FULL_B)
    assert went(first, second, plan=plan).next_label == "C"
    assert went(first, plan=plan).next_label == "B"
    assert went(first, second, plan=plan, marks={"w2": None}).next_label == "B"
    # Entered later for a day before the change: judged by the plan of that time.
    old_only = module("B", "calf", "curl")
    plan = [revision(), changed("ABC", 2, (A, old_only, C))]
    late = done(1, ("squat", "hinge"), "late", entered=99)
    assert labels(went(first, late, second, plan=plan)) == ["A", "B", "B"]


def test_a_module_outside_the_order_counts_and_does_not_move_it() -> None:
    plan = [revision("AB")]
    progress = went(done(0, FULL_A), done(2, FULL_C), plan=plan)
    assert (labels(progress), progress.next_label) == (["A", "C"], "B")
    assert progress.last_done["C"] == DAY + timedelta(days=2)
    # A again is still a repetition of the last place.
    assert went(done(0, FULL_A), done(2, FULL_C), done(3, FULL_B), plan=plan).next_label == "A"


def test_a_module_outside_the_order_between_two_repeated_ones_skips_nothing() -> None:
    plan = [revision("ABC", (A, B, C, module("D", "leg_press", "incline")))]
    outside = done(1, ("leg_press", "incline"))
    progress = went(done(0, FULL_A), outside, plan=plan)
    assert (progress.next_label, progress.after("A")) == ("B", "B")
    progress = went(done(0, FULL_A), outside, done(2, FULL_A), plan=plan)
    assert (labels(progress), progress.next_label, progress.skipped) == (["A", "D", "A"], "B", ())


def test_the_module_after_the_next_one_is_known_for_every_choice() -> None:
    progress = went(done(0, FULL_A))
    assert [progress.after(label) for label in "ABC"] == ["B", "C", "A"]


def test_one_round_of_an_order() -> None:
    for order, expected in (
        ("AB", "AB"),
        ("ABAB", "AB"),
        ("ABABAB", "AB"),
        ("AAAA", "A"),
        ("ABAC", "ABAC"),
        ("ABA", "ABA"),
        ("A", "A"),
    ):
        assert one_round(tuple(order)) == tuple(expected)


# What a line keeps.


def test_a_muscle_line_keeps_the_exercise_trained_last() -> None:
    workouts = [done(0, ("bench", "row", "press")), done(4, ("bench", "row", "raise", "pushdown"))]
    assert kept_exercises(went(*workouts), "A") == {2: "raise", 3: "pushdown"}
    assert kept_exercises(went(workouts[0]), "A") == {2: "press"}
    assert kept_exercises(went(), "A") == {}
    # A swap for one workout does not change the line, and it is found after a change of the plan.
    swapped = {("w4", "raise"): "press"}
    assert kept_exercises(went(*workouts), "A", swapped=swapped)[2] == "press"
    moved = module("A", "*triceps", "bench", "*shoulders")
    progress = went(*workouts, plan=[revision(), changed("ABC", 4, (moved, B, C))])
    assert kept_exercises(progress, "A") == {0: "pushdown", 2: "raise"}


def test_two_lines_of_one_muscle_keep_an_exercise_each() -> None:
    plan = [revision("A", (module("A", "*back", "*back"),))]
    kept = kept_exercises(went(done(0, ("row", "pull_up")), plan=plan), "A")
    assert kept == {0: "row", 1: "pull_up"}


def test_it_is_known_for_which_line_an_exercise_was_trained() -> None:
    found = trained_as(went(done(0, ("incline", "row")), done(2, ("run",))))
    assert {key: (item.label, item.line.exercise_id) for key, item in found.items()} == {
        ("w0", "incline"): ("A", "bench"),
        ("w0", "row"): ("A", "row"),
    }
