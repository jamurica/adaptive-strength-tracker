"""Outcome of a saved target: the next session of the group, compared with the target."""

from datetime import date, timedelta
from decimal import Decimal as D

from ast_app.analytics import Decision, Result, Target, evaluate_outcome
from ast_app.domain import LoadingConvention
from test_progression import START, group, session, weekly

SAVED = START + timedelta(weeks=2)
INPUTS = ("w-input",)


def target(load: str | None = "82.5", sets: int = 3, aim: int = 8) -> Target:
    return Target(
        load_kg=D(load) if load is not None else None,
        sets=sets,
        rep_low=8,
        rep_high=10,
        target_reps=aim,
        target_rir=D(2),
    )


def outcome(sets, wanted: Target | None = None, *, generated_on: date = SAVED, key=None):
    return evaluate_outcome(
        key or group(),
        sets,
        generated_on=generated_on,
        input_workout_ids=INPUTS,
        target=wanted or target(),
    )


def later(load: str | None, reps: list[int], days: int = 2, **kwargs):
    return session(SAVED + timedelta(days), load, reps, **kwargs)


def test_pending_until_a_later_session_exists() -> None:
    history = weekly(("80", [9, 9, 9]), ("80", [10, 10, 10]))
    assert outcome(history) is None


def test_followed_and_met() -> None:
    found = outcome(later("82.5", [8, 9, 8], rir=["2", None, "1"]))
    assert (found.decision, found.result) == (Decision.FOLLOWED, Result.MET)
    assert (found.load_kg, found.sets, found.repetitions) == (D("82.5"), 3, (8, 9, 8))
    assert found.rir == (D(2), None, D(1))


def test_partly_met_and_missed_at_the_target_load() -> None:
    assert outcome(later("82.5", [8, 7, 6])).result == Result.PARTLY_MET
    assert outcome(later("82.5", [7, 7, 6])).result == Result.MISSED


def test_load_tolerance_and_ten_percent_boundary() -> None:
    assert outcome(later("82.51", [8, 8, 8])).decision == Decision.FOLLOWED
    # 10 % of 82.5 is 8.25 kg.
    near = outcome(later("74.25", [9, 9, 9]))
    assert (near.decision, near.result) == (Decision.MODIFIED, Result.NOT_COMPARABLE)
    far = outcome(later("74", [9, 9, 9]))
    assert (far.decision, far.result) == (Decision.NOT_FOLLOWED, Result.NOT_COMPARABLE)
    assert outcome(later("90.75", [8, 8, 8])).decision == Decision.MODIFIED
    assert outcome(later("91", [8, 8, 8])).decision == Decision.NOT_FOLLOWED


def test_a_zero_kilogram_target_allows_one_available_step() -> None:
    # Review P3-4: 10 % of 0 kg is 0, so the band is the target's zero margin.
    added = group(LoadingConvention.ADDED)

    def judged(load: str, margin: D | None):
        return evaluate_outcome(
            added,
            later(load, [8, 8, 8], key=added),
            generated_on=SAVED,
            input_workout_ids=INPUTS,
            target=target("0"),
            zero_margin_kg=margin,
        ).decision

    assert judged("0", D("2.5")) == Decision.FOLLOWED
    assert judged("2.5", D("2.5")) == Decision.MODIFIED
    assert judged("5", D("2.5")) == Decision.NOT_FOLLOWED
    assert judged("2.5", None) == Decision.NOT_FOLLOWED


def test_other_number_of_sets_is_modified_and_still_judged() -> None:
    found = outcome(later("82.5", [8, 8, 8, 8]))
    assert (found.decision, found.result) == (Decision.MODIFIED, Result.MET)


def test_input_workouts_and_earlier_sessions_are_not_outcomes() -> None:
    same_day_input = session(SAVED, "80", [10, 10, 10], workout="w-input")
    before = session(SAVED - timedelta(days=1), "82.5", [8, 8, 8], workout="w-before")
    assert outcome(same_day_input + before) is None
    # A workout on the same day entered after saving counts.
    entered_later = session(SAVED, "82.5", [8, 8, 8], workout="w-same-day")
    found = outcome(same_day_input + before + entered_later)
    assert (found.workout_id, found.decision) == ("w-same-day", Decision.FOLLOWED)


def test_first_later_session_is_used() -> None:
    sets = later("82.5", [8, 8, 8], days=3, workout="w-second")
    sets += later("80", [10, 10, 10], days=1, workout="w-first")
    assert outcome(sets).workout_id == "w-first"


def test_bodyweight_follows_on_sets_only() -> None:
    key = group(LoadingConvention.BODYWEIGHT)
    found = outcome(later(None, [9, 8, 8], key=key), target(None, aim=9), key=key)
    assert (found.decision, found.result) == (Decision.FOLLOWED, Result.PARTLY_MET)


def test_discomfort_is_kept_with_the_outcome() -> None:
    assert outcome(later("82.5", [8, 8, 8], discomfort=3)).discomfort == 3
