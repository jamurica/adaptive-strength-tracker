"""Structure of a pasted notebook (pure package ``ast_app.notation``)."""

from datetime import date

import pytest
from ast_app.domain import LoadingConvention, SetType
from ast_app.notation import (
    DEFAULT_TITLE,
    IssueCode,
    NotebookDocument,
    exercise_sets,
    parse_notebook,
    superset_notes,
)
from ast_app.notation.document import match_name, split_name

TODAY = date(2026, 12, 22)


def read(text: str, year: int = 2026) -> NotebookDocument:
    return parse_notebook(text, year=year, today=TODAY)


def issue_codes(document: NotebookDocument) -> list[tuple[IssueCode, int | None]]:
    return [(issue.code, issue.line) for issue in document.issues]


def names(document: NotebookDocument) -> list[list[str]]:
    return [[exercise.name for exercise in workout.exercises] for workout in document.workouts]


def test_workouts_dates_gyms_and_titles() -> None:
    document = read("12.03 City Gym\nBench 80x8\n13.03.\nSquat 100x5\n")
    first, second = document.workouts
    assert (first.line, first.performed_on, first.gym) == (1, date(2026, 3, 12), "City Gym")
    assert first.default_title == "City Gym"
    assert (second.performed_on, second.gym, second.default_title) == (
        date(2026, 3, 13),
        None,
        DEFAULT_TITLE,
    )
    assert document.issues == []


def test_a_gym_name_may_contain_digits() -> None:
    (workout,) = read("12.03 Gym 24\nBench 80x8").workouts
    assert workout.gym == "Gym 24"


@pytest.mark.parametrize(
    ("line", "name", "sets"),
    [
        ("Bench press 70, 75x9", "Bench press", "70, 75x9"),
        ("Bench press: 80x8", "Bench press", "80x8"),
        ("Romanian deadlift - 90x8", "Romanian deadlift", "90x8"),
        ("T-Bar Row 60x10", "T-Bar Row", "60x10"),
        ("Pull-up x10, 8", "Pull-up", "x10, 8"),
        ("Assisted dip +20x8", "Assisted dip", "+20x8"),
        ("Row 2: 80x8", "Row 2", "80x8"),
        ("Bench 80x8 (tempo 3:1)", "Bench", "80x8 (tempo 3:1)"),
        ("Face pull", "Face pull", ""),
    ],
)
def test_split_of_name_and_sets(line: str, name: str, sets: str) -> None:
    assert split_name(line)[:2] == (name, sets)


def test_a_name_line_takes_the_sets_below_it_and_never_the_exercise_before() -> None:
    document = read("14.03\nLat pulldown 60x10\nAssissted pull up\n+14 x 8, 9\n")
    pulldown, pull_up = document.workouts[0].exercises
    assert pulldown.set_text == "60x10"
    assert (pull_up.line, pull_up.set_text) == (3, "+14 x 8, 9")
    parsed = exercise_sets(pull_up, LoadingConvention.ASSISTANCE)
    assert [(item.weight_kg, item.repetitions) for item in parsed.sets] == [(14, 8), (14, 9)]


def test_lines_of_sets_continue_the_exercise_as_new_groups() -> None:
    (workout,) = read("15.03\nBarbell row 80x8\n85, 90x5\n  x9\n").workouts
    (row,) = workout.exercises
    assert row.set_text == "80x8\n85, 90x5\nx9"
    parsed = exercise_sets(row, LoadingConvention.TOTAL)
    assert parsed.has_errors  # "x9" has no weight in a new group.
    (issue,) = parsed.issues
    assert (issue.code, issue.line, issue.column) == (IssueCode.WEIGHT_MISSING, 4, 3)


def test_set_issues_are_mapped_to_their_line_and_column() -> None:
    (workout,) = read("20.03\nBench press 80x8, 72,5x8\n90x5 r11\n").workouts
    parsed = exercise_sets(workout.exercises[0], LoadingConvention.TOTAL)
    found = [(issue.code, issue.line, issue.column, issue.token) for issue in parsed.issues]
    assert found == [(IssueCode.INVALID_RIR, 3, 6, "r11")]
    (workout,) = read("20.03\nBench press: 72,5x8\n").workouts
    (issue,) = exercise_sets(workout.exercises[0], LoadingConvention.TOTAL).issues
    assert (issue.line, issue.column, issue.token) == (2, 14, "72,5x8")


def test_names_without_sets_lines_without_sets_and_empty_workouts_are_warnings() -> None:
    document = read("15.03\nFace pull\nRower 20 min\nPlank 60s\n16.03\nBieżnia 30 min\n")
    assert names(document) == []
    assert issue_codes(document) == [
        (IssueCode.NAME_WITHOUT_SETS, 2),
        (IssueCode.LINE_WITHOUT_SETS, 3),
        (IssueCode.LINE_WITHOUT_SETS, 4),
        (IssueCode.WORKOUT_WITHOUT_EXERCISES, 1),
        (IssueCode.LINE_WITHOUT_SETS, 6),
        (IssueCode.WORKOUT_WITHOUT_EXERCISES, 5),
    ]
    assert all(issue.severity == "warning" for issue in document.issues)


def test_numbers_alone_stay_an_exercise_for_the_preview_to_judge() -> None:
    # Without "x" and without words, the convention decides: repetitions for bodyweight.
    (workout,) = read("15.03\nPull-up 12, 10, 8\nBench 70, 75\n").workouts
    pull_up, bench = workout.exercises
    assert [item.repetitions for item in exercise_sets(pull_up, LoadingConvention.BODYWEIGHT).sets]
    assert exercise_sets(bench, LoadingConvention.TOTAL).has_errors


@pytest.mark.parametrize(
    "opener",
    ["Superset {", "Superseria {", "Super set {", "Super seria {", "SUPERSET {", "superseria:{"],
)
def test_superset_openers(opener: str) -> None:
    document = read(f"17.03\n{opener}\nCurl 12x12\nPushdown 25x12\n}}\n")
    assert [exercise.superset for exercise in document.workouts[0].exercises] == [1, 1]
    assert document.issues == []


def test_supersets_with_braces_on_their_own_lines_and_inline() -> None:
    text = (
        "17.03\nBench 80x8\nsuper set\n{\nLateral raise 8x15\nFace pull 20x15 }\n"
        "Super seria { Shrug 30x12\n}\nRow 70x10\n"
    )
    (workout,) = read(text).workouts
    assert [(exercise.name, exercise.superset) for exercise in workout.exercises] == [
        ("Bench", None),
        ("Lateral raise", 1),
        ("Face pull", 1),
        ("Shrug", 2),
        ("Row", None),
    ]


def test_superset_numbers_restart_in_each_workout() -> None:
    text = "17.03\nSuperset {\nA 10x10\n}\n18.03\nSuperset {\nB 10x10\n}\n"
    numbers = [[e.superset for e in w.exercises] for w in read(text).workouts]
    assert numbers == [[1], [1]]


def test_a_word_starting_like_superset_is_an_exercise() -> None:
    (workout,) = read("17.03\nSupersets curl 12x12\n").workouts
    assert [(e.name, e.superset) for e in workout.exercises] == [("Supersets curl", None)]


def test_superset_notes_name_the_other_members() -> None:
    (workout,) = read(
        "17.03\nSuperset {\nCurl 12x12\nPushdown 25x12\nDip x10\n}\nRow 70x10\n"
    ).workouts
    notes = superset_notes(workout.exercises, lambda exercise: exercise.name.upper())
    assert notes == [
        "Superset 1 with PUSHDOWN, DIP",
        "Superset 1 with CURL, DIP",
        "Superset 1 with CURL, PUSHDOWN",
        None,
    ]
    (single,) = read("17.03\nSuperset {\nCurl 12x12\n}\n").workouts
    assert superset_notes(single.exercises, lambda exercise: exercise.name) == ["Superset 1"]


def test_brace_errors() -> None:
    document = read("19.03\n}\n{\nSuperset\nCurl 12x12\nSuperset {\nA 1x1\nSuperset {\nB 1x1\n")
    assert issue_codes(document) == [
        (IssueCode.STRAY_BRACE, 2),
        (IssueCode.STRAY_BRACE, 3),
        (IssueCode.SUPERSET_WITHOUT_BRACE, 4),
        (IssueCode.NESTED_SUPERSET, 8),
        (IssueCode.UNCLOSED_SUPERSET, 6),
    ]
    assert read("19.03\nSuperset\n").issues[0].code == IssueCode.SUPERSET_WITHOUT_BRACE


def test_an_unclosed_superset_closes_at_the_next_date() -> None:
    document = read("19.03\nSuperset {\nA 1x1\n20.03\nB 1x1\n")
    assert [[e.superset for e in w.exercises] for w in document.workouts] == [[1], [None]]
    assert issue_codes(document) == [(IssueCode.UNCLOSED_SUPERSET, 2)]


def test_drop_sets_and_words_left_out_of_matching() -> None:
    text = "18.03\nLat pulldown dropset 60x10, 50x8\nCurl drop-set 20x10, 15x8\nLeg extension do odciny 50x12\n"
    pulldown, curl, extension = read(text).workouts[0].exercises
    assert (pulldown.name, pulldown.match_name, pulldown.drop_set) == (
        "Lat pulldown dropset",
        "Lat pulldown",
        True,
    )
    assert (curl.match_name, curl.drop_set) == ("Curl", True)
    assert (extension.match_name, extension.drop_set) == ("Leg extension", False)
    types = [item.set_type for item in exercise_sets(pulldown, LoadingConvention.TOTAL).sets]
    assert types == [SetType.WORKING, SetType.DROP]
    assert match_name("Drop Set lat pulldown  DO ODCINY") == "lat pulldown"


def test_years_rollover_explicit_years_and_year_lines() -> None:
    text = "28.12\nA 1x1\n03.01\nA 1x1\n2024\n05.02\nA 1x1\n10.02.2023\nA 1x1\n11.02\nA 1x1\n"
    document = read(text, year=2025)
    assert [w.performed_on for w in document.workouts] == [
        date(2025, 12, 28),
        date(2026, 1, 3),
        date(2024, 2, 5),
        date(2023, 2, 10),
        date(2023, 2, 11),
    ]
    assert issue_codes(document) == [(IssueCode.YEAR_ROLLOVER, 3)]


def test_invalid_and_future_dates() -> None:
    # An explicit year also sets the year of the dates after it, as a year line does.
    document = read("31.02\nA 1x1\n29.02\nA 1x1\n29.02.2024\nA 1x1\n23.12\nA 1x1\n")
    assert [w.performed_on for w in document.workouts] == [
        None,
        None,
        date(2024, 2, 29),
        date(2024, 12, 23),
    ]
    assert issue_codes(document) == [(IssueCode.INVALID_DATE, 1), (IssueCode.INVALID_DATE, 3)]
    assert issue_codes(read("23.12\nA 1x1\n")) == [(IssueCode.FUTURE_DATE, 1)]
    assert read("22.12\nA 1x1\n").issues == []


def test_an_invalid_date_does_not_move_the_year() -> None:
    document = read("12.03\nA 1x1\n31.02\nA 1x1\n24.11\nA 1x1\n")
    assert document.workouts[2].performed_on == date(2026, 11, 24)


def test_lines_before_the_first_date_and_sets_without_a_name() -> None:
    document = read("Bench 80x8\nSuperset {\n12.03\n85x5\nBench 80x8\n")
    assert issue_codes(document) == [
        (IssueCode.EXERCISE_BEFORE_DATE, 1),
        (IssueCode.EXERCISE_BEFORE_DATE, 2),
        (IssueCode.SETS_WITHOUT_EXERCISE, 4),
    ]
    assert names(document) == [["Bench"]]


def test_a_date_line_with_sets_is_an_error() -> None:
    document = read("12.03 Bench 80x8\n")
    assert issue_codes(document) == [
        (IssueCode.DATE_LINE_WITH_SETS, 1),
        (IssueCode.WORKOUT_WITHOUT_EXERCISES, 1),
    ]


def test_a_continuation_with_a_decimal_weight_is_not_a_date() -> None:
    (workout,) = read("12.03\nCurl 10x12\n12.5, 15x10\n").workouts
    assert workout.exercises[0].set_text == "10x12\n12.5, 15x10"


def test_a_long_name_is_an_error() -> None:
    document = read("12.03\n" + "A" * 121 + " 80x8\n")
    assert issue_codes(document)[0] == (IssueCode.NAME_TOO_LONG, 2)


def test_blank_lines_windows_line_ends_and_indentation_are_ignored() -> None:
    document = read("\r\n  12.03 City Gym\r\n\r\n    Bench 80x8\r\n\t85x5\r\n")
    (workout,) = document.workouts
    assert workout.exercises[0].set_text == "80x8\n85x5"
    assert document.issues == []
