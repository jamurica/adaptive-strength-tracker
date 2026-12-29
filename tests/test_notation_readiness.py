"""The readiness line of a pasted notebook: what is read, what is refused and what stays as it was."""

from datetime import date

import pytest
from ast_app.notation import Issue, IssueCode, NotebookDocument, Readiness, parse_notebook

TODAY = date(2026, 12, 22)


def read(text: str) -> NotebookDocument:
    return parse_notebook(text, year=2026, today=TODAY)


def workout_with(line: str) -> NotebookDocument:
    return read(f"12.03 City Gym\n{line}\nBench press 80x8")


def found(issues: list[Issue]) -> list[tuple[str, str]]:
    return [(issue.code.value, issue.token) for issue in issues]


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("sen 7, energia 3, zakwasy 2", Readiness(7, 3, 2)),
        ("sleep 7, energy 3, soreness 2", Readiness(7, 3, 2)),
        ("Zakwasy 1; SEN 7.5", Readiness(sleep_hours=7.5, soreness=1)),
        ("energia 5", Readiness(energy=5)),
        ("sen: 6.25h, energy - 1,", Readiness(sleep_hours=6.25, energy=1)),
        ("sen 7 h energia 3 zakwasy 2", Readiness(7, 3, 2)),
        ("sen 7,energia 3,zakwasy 2", Readiness(7, 3, 2)),
        ("sen=7 godz., energia=3", Readiness(sleep_hours=7, energy=3)),
        ("sen 7 godzin", Readiness(sleep_hours=7)),
        ("sleep 6.5 hours", Readiness(sleep_hours=6.5)),
        # The ends of the scales. Zero hours are a value, not a missing one.
        ("sen 0, energia 1, zakwasy 1", Readiness(0, 1, 1)),
        ("sen 24, energia 5, zakwasy 5", Readiness(24, 5, 5)),
    ],
)
def test_values_are_read(line: str, expected: Readiness) -> None:
    document = workout_with(line)
    [workout] = document.workouts
    assert workout.readiness == expected
    assert document.issues == []
    assert [exercise.name for exercise in workout.exercises] == ["Bench press"]


@pytest.mark.parametrize(
    ("line", "issues"),
    [
        ("sen 25", [("invalid_sleep", "sen 25")]),
        ("sen 24.5", [("invalid_sleep", "sen 24.5")]),
        ("sen 7,5", [("invalid_sleep", "sen 7,5")]),
        ("sen 7:30", [("invalid_sleep", "sen 7:30")]),
        ("sen 6-7", [("invalid_sleep", "sen 6-7")]),
        ("sen -7", [("invalid_sleep", "sen -7")]),
        ("sen ok. 7, energia 3", [("invalid_sleep", "sen ok. 7")]),
        ("energia 0", [("invalid_energy", "energia 0")]),
        ("energia 6", [("invalid_energy", "energia 6")]),
        ("energia 3.5", [("invalid_energy", "energia 3.5")]),
        ("energia 3/5", [("invalid_energy", "energia 3/5")]),
        ("energia 3h", [("invalid_energy", "energia 3h")]),
        ("zakwasy 10", [("invalid_soreness", "zakwasy 10")]),
        ("sen 7, zakwasy brak", [("invalid_soreness", "zakwasy brak")]),
        ("sen 7, energia", [("invalid_energy", "energia")]),
        ("sen 7, 3, 2", [("unrecognized_readiness", "3"), ("unrecognized_readiness", "2")]),
        ("sen 7, stres 3", [("unrecognized_readiness", "stres 3")]),
        ("sen 7,, energia 3", [("empty_entry", ",")]),
        ("sen 7;; energia 3", [("empty_entry", ";")]),
        ("sen 7, 5", [("unrecognized_readiness", "5")]),
        ("sen ~7", [("invalid_sleep", "sen ~7")]),
        ("sen 7, sen 8", [("repeated_readiness", "sen 8")]),
        ("sen 7, sleep 7", [("repeated_readiness", "sleep 7")]),
        ("sen 30, sen 8", [("invalid_sleep", "sen 30"), ("repeated_readiness", "sen 8")]),
    ],
)
def test_a_wrong_value_is_an_error_and_never_a_guess(
    line: str, issues: list[tuple[str, str]]
) -> None:
    document = workout_with(line)
    assert found(document.issues) == issues
    assert all(issue.severity == "error" and issue.line == 2 for issue in document.issues)
    # The refused field has no value, except the first of two readable ones.
    refused = {code.removeprefix("invalid_") for code, _ in issues if code.startswith("invalid_")}
    values = document.workouts[0].readiness
    for name, value in (("sleep", values.sleep_hours), ("energy", values.energy)):
        assert name not in refused or value is None


def test_an_error_points_at_its_place_in_the_line() -> None:
    [issue] = workout_with("  sen 7, energia 9").issues
    assert (issue.line, issue.column, issue.token) == (2, 10, "energia 9")


def test_values_can_stand_on_several_lines_but_each_only_once() -> None:
    document = read("12.03\nsen 7\nBench press 80x8\nenergia 3\nsen 8")
    assert document.workouts[0].readiness == Readiness(sleep_hours=7, energy=3)
    assert found(document.issues) == [("repeated_readiness", "sen 8")]


def test_every_workout_has_its_own_values() -> None:
    document = read("12.03\nsen 7\nSquat 80x8\n13.03\nSquat 80x8\n14.03\nenergia 2\nSquat 80x8")
    assert [item.readiness for item in document.workouts] == [
        Readiness(sleep_hours=7),
        Readiness(),
        Readiness(energy=2),
    ]


def test_the_line_leaves_the_exercise_and_the_superset_around_it_open() -> None:
    document = read(
        "12.03\nSquat\nsen 7\n80x8\nenergia 3\n85x5\nSuperset {\nCurl 12x12\nzakwasy 2 }"
    )
    [workout] = document.workouts
    assert [(item.name, item.set_text) for item in workout.exercises] == [
        ("Squat", "80x8\n85x5"),
        ("Curl", "12x12"),
    ]
    assert workout.readiness == Readiness(7, 3, 2)
    assert document.issues == []


def test_a_line_outside_a_workout_or_on_the_date_line_is_an_error() -> None:
    document = read("sen 7\n12.03 sen 7, energia 3\nSquat 80x8")
    assert [(issue.code, issue.line) for issue in document.issues] == [
        (IssueCode.READINESS_BEFORE_DATE, 1),
        (IssueCode.DATE_LINE_WITH_READINESS, 2),
    ]
    assert document.workouts[0].gym is None
    assert not document.workouts[0].readiness.recorded


@pytest.mark.parametrize("text", ["City Gym, sen 7", "zakwasy 2", "energia 3, sen 7"])
def test_one_value_on_the_date_line_is_not_lost_in_the_name_of_a_gym(text: str) -> None:
    document = read(f"12.03 {text}\nSquat 80x8")
    assert [issue.code for issue in document.issues] == [IssueCode.DATE_LINE_WITH_READINESS]


def test_text_beside_the_values_is_skipped_with_a_warning() -> None:
    document = workout_with("sen 6h, zmęczony")
    assert document.workouts[0].readiness == Readiness(sleep_hours=6)
    [issue] = document.issues
    assert (issue.code, issue.severity, issue.token) == ("readiness_text", "warning", "zmęczony")


def test_a_wrong_value_on_a_day_without_exercises_blocks_nothing() -> None:
    document = read(
        "10.03\nsen 30\nSquat 80x8\n12.03 sen 7, energia 3\nsen 40, choroba 2\n13.03\nSquat 80x8"
    )
    assert len(document.workouts) == 2
    assert [(issue.code, issue.line) for issue in document.issues] == [
        ("invalid_sleep", 2),
        ("workout_without_exercises", 4),
    ]


def test_a_line_before_the_brace_of_a_superset_does_not_break_it() -> None:
    document = read("12.03\nSuperset\nsen 7\n{\nCurl 12x12\nPushdown 25x12\n}")
    [workout] = document.workouts
    assert [item.superset for item in workout.exercises] == [1, 1]
    assert (workout.readiness.sleep_hours, document.issues) == (7, [])


@pytest.mark.parametrize("line", ["energıa 3", "ENERGİA 3", "ſen 7"])
def test_a_word_with_a_letter_of_another_alphabet_is_no_readiness(line: str) -> None:
    document = workout_with(line)
    assert not document.workouts[0].readiness.recorded


def test_other_lines_with_these_words_keep_their_meaning() -> None:
    document = read(
        "12.03 Energy 24\nEnergy 80x8\nSleeper row 60x10\nEnergia: 70, 75x9\nSleep\n40x8\n"
        "Bike energy 20 min\nsen dobry"
    )
    [workout] = document.workouts
    assert workout.gym == "Energy 24"
    assert [(item.name, item.set_text) for item in workout.exercises] == [
        ("Energy", "80x8"),
        ("Sleeper row", "60x10"),
        ("Energia", "70, 75x9"),
        ("Sleep", "40x8"),
    ]
    assert not workout.readiness.recorded
    assert [item.text for item in document.cardio] == ["Bike energy 20 min"]
    assert found(document.issues) == [("name_without_sets", "sen dobry")]
