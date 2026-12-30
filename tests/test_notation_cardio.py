"""Cardio lines of a notebook: the kind, the time, the distance and what is asked (synthetic)."""

from datetime import date

import pytest
from ast_app.cardio_pace import pace_of
from ast_app.domain import CardioKind, LoadingConvention
from ast_app.notation import (
    CardioQuestion,
    IssueCode,
    NotebookDocument,
    Reading,
    exercise_sets,
    parse_notebook,
)
from ast_app.notation.cardio import read_cardio


def read(text: str) -> NotebookDocument:
    return parse_notebook(text, year=2026, today=date(2026, 12, 20))


@pytest.mark.parametrize(
    ("line", "kind", "duration", "distance", "note"),
    [
        # The three forms of the request, with the values worked out by hand.
        ("Basen 600m x25 min", "pool", 1500, 600, None),
        ("Basen 200m 10 min", "pool", 600, 200, None),
        ("Bieżnia 1.2 km 5:20 min", "treadmill", 320, 1200, None),
        ("Treadmill: 1,2 km, 5:20 min", "treadmill", 320, 1200, None),
        ("Bieg 5 km 5:20/km", "run", 1600, 5000, None),
        ("Bieg 5:20/km 5 km", "run", 1600, 5000, None),
        ("Bieg 5 min/km 25 min", "run", 1500, 5000, None),
        ("Bieg 5 km 26:40, tempo 5:20/km", "run", 1600, 5000, None),
        ("Bieg 5 km 25:30", "run", 1530, 5000, None),
        ("Run 5k 25 min", "run", 1500, 5000, None),
        ("5 km bieg 25 min", "run", 1500, 5000, None),
        ("Basen kraul 600m 2:05/100m", "pool", 750, 600, "kraul"),
        ("Swim 600mx25min", "pool", 1500, 600, None),
        ("Basen 600 metrów 25 minut", "pool", 1500, 600, None),
        ("Rower 12 km/h 30 min", "bike", 1800, 6000, None),
        ("Rower 1:20 h 20km", "bike", 4800, 20000, None),
        ("Rower 1:05:30", "bike", 3930, None, None),
        ("Bike 1h20m", "bike", 4800, None, None),
        ("Bike 1h20", "bike", 4800, None, None),
        ("Rower 1 h 10 km", "bike", 3600, 10000, None),
        ("Rower 25 min 30 s", "bike", 1530, None, None),
        ("Rower 45'", "bike", 2700, None, None),
        ("Bieg 1 h 5 min 30 s", "run", 3930, None, None),
        ("Bieg 10 km 1h5m30s", "run", 3930, 10000, None),
        ("Bieg 5 km 25'30\"", "run", 1530, 5000, None),
        ("Bieg 5 km 25'30''", "run", 1530, 5000, None),
        # Without a number that could begin a set.
        ("Bieg ~5 km ~25 min", "run", 1500, 5000, None),
        ("Bike 1.5h", "bike", 5400, None, None),
        ("Orbitrek 20 min (lekko)", "elliptical", 1200, None, "lekko"),
        ("Bieg na bieżni 20 min", "treadmill", 1200, None, None),
        ("Spacer 5 km", "other", None, 5000, "Spacer"),
        ("Rowing machine 2 km 8 min", "other", 480, 2000, "Rowing machine"),
        ("Bieg poranny 5 km, 26 min (deszcz)", "run", 1560, 5000, "poranny; deszcz"),
    ],
)
def test_a_line_is_read(
    line: str, kind: str, duration: int | None, distance: int | None, note: str | None
) -> None:
    document = read(f"12.03\n{line}\n")
    [entry] = document.cardio
    found = entry.read
    assert (found.kind, found.duration_s, found.distance_m) == (kind, duration, distance)
    assert (found.note, found.question) == (note, None)
    assert (entry.text, entry.line, entry.performed_on) == (line, 2, date(2026, 3, 12))
    assert (document.workouts, document.issues) == ([], [])


@pytest.mark.parametrize(
    ("line", "question", "readings"),
    [
        ("Rower 20 km 1:20", "time_without_unit", (Reading(80, 20000), Reading(4800, 20000))),
        ("Bieg 30m", "metres_or_minutes", (Reading(None, 30), Reading(1800, None))),
        ("Basen 20 x 25m", "unread_number", ()),
        ("Basen 4x50m 10 min", "unread_number", ()),
        ("Rower 10 km x 2", "unread_number", ()),
        ("Bike 5.20 min", "unread_number", ()),
        ("Run 2 miles 20 min", "unread_number", ()),
        ("Swim 1.200 m 30 min", "unread_number", ()),
        ("Bieg 0 km", "unread_number", ()),
        ("Bieg 0:00/km 5 km", "unread_number", ()),
        ("Bieg 900000 km 5:00/km", "unread_number", ()),
        ("Bieg 5 km 3 km 20 min", "several_values", ()),
        ("Basen, rower 30 min", "kind_unclear", ()),
        ("Bieg 5 km 30 min 5:20/km", "pace_differs", ()),
        ("Bieg 5:20/km", "no_values", ()),
        ("Bieg 5 m 25 min", "unlikely_speed", ()),
        ("Basen 600 km 25 min", "unlikely_speed", ()),
    ],
)
def test_what_is_not_certain_is_asked(line: str, question: str, readings: tuple) -> None:
    [entry] = read(f"12.03\n{line}\n").cardio
    assert entry.read.question == CardioQuestion(question)
    assert entry.read.readings == readings


@pytest.mark.parametrize(
    "line",
    [
        "Rowerek 3x20",
        "Rowerek 2: 15x10",
        "Bieg bokserski 10x30",
        "Bike crunch 20kg x 15 (30 s)",
        "Bench 80x8 (rower 5 min)",
        "Walking lunges 20x10",
        "Swimmer press 40x10 (2 min rest)",
    ],
)
def test_a_line_of_sets_is_never_cardio(line: str) -> None:
    document = read(f"12.03\n{line}\n")
    assert document.cardio == []
    assert len(document.workouts[0].exercises) == 1


@pytest.mark.parametrize(
    ("line", "sets"),
    [
        ("Bench 80x8, rower 10 min", 1),
        ("Rower 10 min, bench 80x8", 0),
        ("Bench 80x8 potem bieg 1 km", 0),
        ("Ab bike 3x20 1 min", 0),
        ("Basen-BWx10 s\n80x8", 1),
    ],
)
def test_a_line_with_sets_and_cardio_keeps_its_exercise(line: str, sets: int) -> None:
    """As cardio the set would be gone after one answer. The error says to write two lines."""
    document = read(f"12.03\n{line}\n")
    assert document.cardio == []
    [exercise] = document.workouts[0].exercises
    parsed = exercise_sets(exercise, LoadingConvention.TOTAL)
    assert len(parsed.sets) == sets
    assert parsed.issues or "\n" in line


@pytest.mark.parametrize("line", ["Basen 20 x 25m", "Bieg 5x400m", "Bieżnia 10x1 min"])
def test_one_repeat_is_not_offered_as_the_whole_entry(line: str) -> None:
    [entry] = read(f"12.03\n{line}\n").cardio
    assert (entry.read.duration_s, entry.read.distance_m) == (None, None)
    [entry] = read("12.03\nBasen 24x25m 30 min\n").cardio
    assert (entry.read.duration_s, entry.read.distance_m) == (1800, None)


@pytest.mark.parametrize(
    ("text", "kind", "duration", "distance"),
    [
        ("12.5 km rower 30 min", "bike", 1800, 12500),
        ("10.2 km bieg", "run", None, 10200),
        ("1.5 h rower", "bike", 5400, None),
        ("Bieżnia\n1.2 km 5:20 min", "treadmill", 320, 1200),
        ("Bieżnia\n1.2 km", "treadmill", None, 1200),
        ("Bieżnia\n1.2 km w 5:20 min", "treadmill", 320, 1200),
    ],
)
def test_a_distance_at_the_start_of_a_line_is_no_date(
    text: str, kind: str, duration: int | None, distance: int
) -> None:
    document = read(f"12.03\nBench 80x8\n{text}\nRow 50x10\n")
    [entry] = document.cardio
    assert (entry.read.kind, entry.read.duration_s, entry.read.distance_m) == (
        kind,
        duration,
        distance,
    )
    assert (entry.performed_on, entry.read.question) == (date(2026, 3, 12), None)
    [workout] = document.workouts
    assert [exercise.name for exercise in workout.exercises] == ["Bench", "Row"]


@pytest.mark.parametrize("gym", ["KM Gym", "Km Gym 24", "H Club", "Minsk Gym", "Basen 600m 25 min"])
def test_a_gym_that_begins_like_a_unit_stays_a_gym(gym: str) -> None:
    [workout] = read(f"12.05 {gym}\nBench 80x8\n").workouts
    assert (workout.performed_on, workout.gym) == (date(2026, 5, 12), gym)


def test_words_without_a_kind_are_no_cardio() -> None:
    for line in ("Plank 60 s", "Farmer walk 40 m", "Walking lunges 20 m", "Step-up 5 min"):
        assert read_cardio(line) is None


def test_the_workout_of_the_day_is_the_same_with_and_without_cardio() -> None:
    before = (
        "12.03 Synthetic gym\nsen 7\nBench 80x8\nSuperset {\nCurl 10x12\nDip x10\n}\nRow 50x10\n"
    )
    with_cardio = before.replace("Superset {", "Rower 20 min\nSuperset {").replace(
        "Row 50x10\n", "Row 50x10\n5 km bieg 25 min\nBasen\n600m\n25 min\n"
    )
    first, second = read(before), read(with_cardio)

    def content(document: NotebookDocument) -> list:
        return [
            (item.gym, item.readiness, [(e.name, e.set_text, e.superset) for e in item.exercises])
            for item in document.workouts
        ]

    assert content(first) == content(second)
    assert second.issues == []
    # The third one stands on three lines.
    assert [entry.text for entry in second.cardio] == [
        "Rower 20 min",
        "5 km bieg 25 min",
        "Basen 600m 25 min",
    ]


def test_cardio_on_a_date_line_is_read_and_the_workout_keeps_its_gym() -> None:
    document = read("12.03 Basen 600m 25 min\n13.03 Basen 600m 25 min\nBench 80x8\n")
    assert [entry.performed_on.day for entry in document.cardio if entry.performed_on] == [12, 13]
    assert [workout.gym for workout in document.workouts] == ["Basen 600m 25 min"]
    assert document.issues == []


def test_readiness_of_a_day_with_only_cardio_is_left_out_with_a_warning() -> None:
    document = read("12.03\nsen 7\nBasen 600m 25 min\n")
    assert [(item.code, item.severity) for item in document.issues] == [
        (IssueCode.READINESS_OF_CARDIO, "warning")
    ]


def test_a_date_that_is_wrong_is_kept_as_none() -> None:
    [entry] = read("31.02\nBasen 600m 25 min\n").cardio
    assert entry.performed_on is None


@pytest.mark.parametrize(
    ("kind", "duration", "distance", "value", "unit"),
    [
        ("pool", 1500, 600, 250, "per_100_m"),
        ("pool", 600, 200, 300, "per_100_m"),
        ("treadmill", 320, 1200, 267, "per_km"),
        ("run", 1600, 5000, 320, "per_km"),
        ("bike", 4800, 20000, 15.0, "km_per_hour"),
        ("elliptical", 1800, 5000, 10.0, "km_per_hour"),
        ("other", 3600, 4000, 4.0, "km_per_hour"),
    ],
)
def test_the_pace_has_the_unit_of_its_kind(
    kind: str, duration: int, distance: int, value: float, unit: str
) -> None:
    pace = pace_of(CardioKind(kind), duration, distance)
    assert pace is not None
    assert (pace.value, pace.unit) == (value, unit)
    assert pace_of(CardioKind(kind), duration, None) is None
    assert pace_of(CardioKind(kind), None, distance) is None
