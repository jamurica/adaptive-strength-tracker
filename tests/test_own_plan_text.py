"""The text of an own plan: every example of docs/PLAN_TEXT.md, errors, both ways and the API.

Synthetic names and numbers only.
"""

import random
import re
import unicodedata
from collections.abc import Callable
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest
from ast_app.domain import PlanMuscle, personal_name_key
from ast_app.planning.own_plan import PlanLine, PlanModule
from ast_app.planning.plan_text import (
    MESSAGES,
    MUSCLE_KEYS,
    MUSCLE_WORDS,
    NOTES,
    PlanIssueCode,
    PlanText,
    ReadLine,
    read_plan,
    write_plan,
    written_number,
)
from fastapi.testclient import TestClient

API = "/api/v1"
GUIDE = Path(__file__).resolve().parents[1] / "docs" / "PLAN_TEXT.md"
FENCE = re.compile(r"^```(?P<kind>\w+)\n(?P<body>.*?)^```\s*$", re.M | re.S)


def shown_line(line: ReadLine) -> str:
    parts = [f"any exercise for {line.muscle.value}" if line.muscle else line.name]
    reps = "–".join(map(str, line.rep_range)) if line.rep_range else ""
    if line.sets is not None:
        parts.append(f"{line.sets} × {reps}".rstrip())
    elif reps:
        parts.append(reps)
    for word, load in (("target", line.target_load_kg), ("start", line.start_load_kg)):
        if load is not None:
            by = f" by {line.target_by}" if word == "target" and line.target_by else ""
            parts.append(f"{word} {written_number(load)}{by}")
    return "  " + " | ".join(parts)


def shown(found: PlanText) -> str:
    """What the page shows, or only the problems when there are any."""
    if found.issues:
        return "".join(
            f"line {item.line}: {item.code.value} ({item.token})\n" for item in found.issues
        )
    rows = [f"{found.name or 'no name'}: {', '.join(found.order)}"]
    for module in found.modules:
        rows.append(f"{module.label} {module.name or ''}".rstrip())
        rows += [shown_line(line) for line in module.lines]
    return "\n".join(rows) + "\n"


def guide_examples() -> list[tuple[str, str]]:
    blocks = [(match["kind"], match["body"]) for match in FENCE.finditer(GUIDE.read_text("utf-8"))]
    assert [kind for kind, _body in blocks] == ["plan", "result"] * (len(blocks) // 2)
    return [(blocks[at][1], blocks[at + 1][1]) for at in range(0, len(blocks), 2)]


def test_every_example_of_the_guide() -> None:
    examples = guide_examples()
    assert len(examples) == 5
    for text, result in examples:
        assert shown(read_plan(text)) == result, text


def test_the_guide_lists_every_muscle_with_its_words() -> None:
    rows = re.findall(
        r"^\| ([A-Z][a-z ]+) \| ([^|`]+) \|$",
        GUIDE.read_text("utf-8").split("## Muscles")[1],
        re.M,
    )
    written = [tuple(words.split(", ")) for name, words in rows if name != "Muscle"]
    assert written == [MUSCLE_WORDS[muscle] for muscle in PlanMuscle]
    # No word stands for two muscles.
    assert len(MUSCLE_KEYS) == sum(len(words) for words in MUSCLE_WORDS.values())


def codes(text: str) -> list[tuple[int | None, str, str]]:
    return [(item.line, item.code.value, item.token) for item in read_plan(text).issues]


def test_every_problem_names_its_line() -> None:
    cases: dict[str, list[tuple[int | None, str, str]]] = {
        "": [(None, "empty", "")],
        "\n  \n": [(None, "empty", "")],
        "Plan: Only a name": [(None, "empty", "")],
        "Bench 3x8": [(1, "line_before_module", "Bench 3x8")],
        "Day 1: Push\nBench 3x8\nRow 80x8": [
            (1, "unknown_heading", "Day 1:"),
            (3, "load_first", "80x8"),
        ],
        "A:\nBench\nNotes: slow": [(3, "unknown_heading", "Notes:")],
        "Plan: One\nPlan: Two\nA:\nBench": [(2, "repeated_heading", "Plan")],
        "Order: A\nOrder: A\nA:\nBench": [(2, "repeated_heading", "Order")],
        "A:\nBench\nA:\nRow": [(3, "repeated_module", "A")],
        "A:\n\nB:\nRow": [(1, "empty_module", "A")],
        "Order: first A then B\nA:\nRow": [(1, "order_unreadable", "first A then B")],
        "Order:\nA:\nRow": [(1, "order_unreadable", "")],
        "Order: A, D, D\nA:\nRow": [(1, "order_unknown", "D")],
        "Order: A\nA:\nRow\nB:\nBench": [(4, "not_in_order", "B")],
        f"Order: {'A ' * 15}\nA:\nRow": [(1, "order_too_long", "")],
        "A:\n3x8-12": [(2, "name_missing", "3x8-12")],
        f"A:\n{'x' * 121}": [(2, "name_too_long", "x" * 121)],
        "A:\nBench 80x8x3": [(2, "load_first", "80x8x3")],
        "A:\nBench 72,5x8": [(2, "load_first", "72,5x8")],
        "A:\nBench 11x8": [(2, "load_first", "11x8")],
        "A:\nBench 0x8": [(2, "sets_limit", "0x8")],
        "A:\nBench 3x0": [(2, "reps_limit", "3x0")],
        "A:\nBench 3x21": [(2, "reps_limit", "3x21")],
        "A:\nBench 3x15-25": [(2, "reps_limit", "3x15-25")],
        "A:\nBench 3x1": [(2, "one_repetition", "3x1")],
        "A:\nBench 3x8-8": [(2, "range_order", "3x8-8")],
        "A:\nBench 80 kg": [(2, "load_without_word", "80 kg")],
        "A:\nBench target": [(2, "load_missing", "target")],
        "A:\nBench target 1001": [(2, "load_limit", "target 1001")],
        "A:\nBench target 90 by 2027-02-30": [(2, "date_unreadable", "by 2027-02-30")],
        "A:\nBench target 90 do 31.13.2027": [(2, "date_unreadable", "do 31.13.2027")],
        "A:\nBench target 90 by 0000-01-01": [(2, "date_unreadable", "by 0000-01-01")],
        "A:\nBench 3x8 by 2027-03-31": [(2, "date_without_target", "by 2027-03-31")],
        "A:\nBench by 2027-03-31 target 90": [(2, "date_without_target", "by 2027-03-31")],
        "A:\nBench target 90 by 31.03": [(2, "not_understood", "by 31.03")],
        "A:\nBench target 90 by 2027-03-31 by 2027-04-30": [(2, "repeated_value", "by 2027-04-30")],
        "A:\nbarki start 10": [(2, "load_for_muscle", "barki")],
        "A:\nBench 3x8 4x8": [(2, "repeated_value", "4x8")],
        "A:\nBench 3x8 5-8": [(2, "repeated_value", "5-8")],
        "A:\nBench start 20 start 30": [(2, "repeated_value", "start 30")],
        "A:\nBench 3x8 RIR 2": [(2, "not_understood", "RIR 2")],
        "A:\nPlank 3x30s": [(2, "not_understood", "3x30s")],
        "A:\nBench 4x5/5/5": [(2, "not_understood", "4x5/5/5")],
        "A:\n" + "Bench\n" * 13: [(14, "too_many_lines", "")],
        "\n".join(f"{letter}:\nBench" for letter in "ABCDEFGHIJK"): [(21, "too_many_modules", "K")],
    }
    for text, expected in cases.items():
        assert codes(text) == expected, text
    seen = {code for expected in cases.values() for _line, code, _token in expected}
    library = {
        PlanIssueCode.REPEATED_EXERCISE,
        PlanIssueCode.LOAD_FOR_BODYWEIGHT,
        PlanIssueCode.LOAD_ZERO,
    }
    assert seen == {code.value for code in PlanIssueCode if code not in library}
    assert set(MESSAGES) == set(PlanIssueCode) and set(NOTES) <= set(PlanIssueCode)


@pytest.mark.parametrize(
    ("written", "sets", "reps", "target", "start"),
    [
        ("4x5-8", 4, (5, 8), None, None),
        ("4 × 5 – 8", 4, (5, 8), None, None),
        ("4X5-8.", 4, (5, 8), None, None),
        ("4*5-8", 4, (5, 8), None, None),
        ("3x10", 3, (8, 10), None, None),
        ("3x2", 3, (1, 2), None, None),
        ("10x3", 10, (1, 3), None, None),
        ("3x", 3, None, None, None),
        ("5-8", None, (5, 8), None, None),
        ("target 100 4x5-8", 4, (5, 8), D(100), None),
        ("4x5-8, cel: 100kg", 4, (5, 8), D(100), None),
        ("start 0", None, None, None, D(0)),
        ("- 3x8-12 start 22,5 target 30.5", 3, (8, 12), D("30.5"), D("22.5")),
    ],
)
def test_the_ways_of_writing_one_line(written, sets, reps, target, start) -> None:
    found = read_plan(f"A\nPodciąganie 45° (wąsko) {written}")
    assert found.issues == []
    [line] = found.modules[0].lines
    assert line.name == "Podciąganie 45° (wąsko)"
    assert (line.sets, line.rep_range) == (sets, reps)
    assert (line.target_load_kg, line.start_load_kg) == (target, start)


def test_the_ways_of_writing_a_date() -> None:
    for written in (
        "target 100 by 2027-03-31 3x5-8",
        "3x5-8, cel 100 kg do 31.03.2027.",
        "3x5-8 target 100, BY 31.3.2027",
    ):
        found = read_plan(f"A:\nWznosy do boku {written}")
        assert found.issues == [], written
        [line] = found.modules[0].lines
        assert (line.name, line.sets, line.target_load_kg, line.target_by) == (
            "Wznosy do boku",
            3,
            D(100),
            date(2027, 3, 31),
        )


def test_pasted_letters_and_invisible_signs_do_not_matter() -> None:
    """Some programs copy "ń" as "n" with an accent of its own, or add signs that nobody sees."""
    text = (
        "Plan: Góra\nKolejność: A, B\n\nDzień A: Wyciskanie\nłydki 3x12-15\n"
        "\nModuł B:\nŻółwie pompki 4x5-8 cel 82,5\n"
    )
    plain = read_plan(text)
    assert (plain.name, plain.order, plain.issues) == ("Góra", ["A", "B"], [])
    apart = unicodedata.normalize("NFD", text)
    assert apart != text
    assert read_plan(apart) == plain
    hidden = "\ufeff" + text.replace("A:", "A\u200b:").replace("4x5", "\u20604x5").replace(
        "82,5", "82,5\u200d"
    )
    read = read_plan(hidden)
    assert read.issues == []
    assert [line.name for module in read.modules for line in module.lines] == [
        "łydki",
        "Żółwie pompki",
    ]


def test_a_number_without_end_is_a_problem_of_its_line() -> None:
    nines = "9" * 5000
    for written, code in (
        (f"3x{nines}", "reps_limit"),
        (f"3x5-{nines}", "reps_limit"),
        (f"{nines}-8", "reps_limit"),
        (f"{nines}x8", "load_first"),
        (f"target {nines}", "load_limit"),
    ):
        assert codes(f"A:\nBench {written}") == [(2, code, written)]


def test_a_muscle_must_be_the_whole_name() -> None:
    lines = (
        read_plan("A:\nBARKI 3x\nŁydki\nlydki\nBack squat\nShoulder Press\nback - 3x8")
        .modules[0]
        .lines
    )
    assert [line.muscle for line in lines] == [
        PlanMuscle.SHOULDERS,
        PlanMuscle.CALVES,
        PlanMuscle.CALVES,
        None,
        None,
        PlanMuscle.BACK,
    ]


@pytest.mark.parametrize(
    "order", ["A, B, A, C", "A B A C", "a→b→a→c", "A - B - A - C", "ABAC", "A; B; A; C."]
)
def test_the_ways_of_writing_the_order(order: str) -> None:
    found = read_plan(f"Kolejność: {order}\nA: x\nBench\nmoduł B: y\nRow\nDay C:\nSquat")
    assert (found.issues, found.order) == ([], ["A", "B", "A", "C"])
    assert [module.name for module in found.modules] == ["x", "y", None]


NAMES = [
    "Barbell Bench Press",
    "Pull-Up",
    "Squat 5x5",
    "Back",
    "45-90 rotation",
    "Start position pull",
    "Target",
    'Row "wide"',
    '"Best" row',
    "- Dash row",
    "1. First row",
    "A",
    "A: row",
    "Day 1: row",
    "Order: row",
    "Wyciskanie, skos (30°)",
    "Curl 20 kg",
    "3x",
    "Wznosy do boku",
    "Row by 2027-03-31",
]


def same_line(read: ReadLine, line: PlanLine, name: str) -> bool:
    fields = ("muscle", "sets", "rep_range", "target_load_kg", "target_by", "start_load_kg")
    return all(getattr(read, field) == getattr(line, field) for field in fields) and (
        line.muscle is not None or read.name == name
    )


def test_a_plan_written_out_reads_back_as_the_same_plan() -> None:
    """Fixed seed: any lines, with names that look like something else."""
    pick = random.Random(93)
    exercise_names = {str(at): name for at, name in enumerate(NAMES)}

    def value(choices: list) -> object:
        return pick.choice([None, *choices])

    for _round in range(300):
        modules = []
        for label in pick.sample(["A", "B", "C", "D1", "D2"], pick.randint(1, 5)):
            lines = []
            for _line in range(pick.randint(1, 6)):
                low = pick.randint(1, 19)
                common = {
                    "sets": value([1, 3, 10]),
                    "rep_range": value([(low, pick.randint(low + 1, 20))]),
                }
                if pick.random() < 0.3:
                    lines.append(PlanLine(muscle=pick.choice(list(PlanMuscle)), **common))
                    continue
                target = value([D("100"), D("22.5"), D("1000")])
                lines.append(
                    PlanLine(
                        exercise_id=pick.choice(list(exercise_names)),
                        target_load_kg=target,
                        target_by=value([date(2027, 3, 31)]) if target else None,
                        start_load_kg=value([D("0"), D("1.25")]),
                        **common,
                    )
                )
            name = value(["Bench day", "3x8", "A: x"])
            modules.append(PlanModule(label=label, name=name, lines=tuple(lines)))
        labels = [module.label for module in modules]
        order = labels + pick.choices(labels, k=pick.randint(0, 5))
        text = write_plan("Synthetic: plan", order, modules, exercise_names)
        found = read_plan(text)
        assert found.issues == [], text
        assert (found.name, found.order) == ("Synthetic: plan", order)
        assert [(item.label, item.name) for item in found.modules] == [
            (item.label, item.name) for item in modules
        ]
        for read, module in zip(found.modules, modules, strict=True):
            for got, line in zip(read.lines, module.lines, strict=True):
                assert same_line(got, line, exercise_names.get(line.exercise_id or "", "")), text


def test_random_text_is_read_or_refused_and_never_breaks() -> None:
    pick = random.Random(7)
    pieces = [
        *"AB:x×-–,.;\"'()0123456789 \n\t",
        *("Order:", "Plan:", "target", "start", "cel", "by", "do", "3x8", "80x8"),
        *("2027-03-31", "31.03.2027", "kg", "plecy", "Bench"),
        *("łydki", "→", "\u00a0", "\x00", "½", "²", "٣x٨"),
    ]
    for _round in range(3000):
        text = "".join(pick.choices(pieces, k=pick.randint(1, 60)))
        found = read_plan(text)
        lines = text.splitlines()
        for issue in found.issues:
            assert issue.line is None or 1 <= issue.line <= len(lines)
        for module in found.modules:
            for line in module.lines:
                assert line.sets is None or 1 <= line.sets <= 10
                assert line.rep_range is None or 1 <= line.rep_range[0] < line.rep_range[1] <= 20
        assert found.modules or found.issues


# The API: names, nothing saved, and the form of a saved plan.


@pytest.fixture
def exercises(client: TestClient, run_seed: Callable[[], int]) -> dict[str, str]:
    assert run_seed() > 0
    found = client.get(f"{API}/exercises", params={"limit": 200}).json()
    return {item["canonical_name"]: item["id"] for item in found}


def parse(client: TestClient, text: str, **values: object) -> dict:
    response = client.post(f"{API}/plans/parse", json={"text": text} | values)
    assert response.status_code == 200, response.text
    return response.json()


def test_names_are_matched_as_in_the_notes(client: TestClient, exercises: dict[str, str]) -> None:
    text = "A:\nbarbell bench press 4x5-8 target 100\nDumbbell Press 3x10 start 20\nzzz qqq\nbarki"
    found = parse(client, text)
    exact, unclear, unknown, muscle = found["modules"][0]["items"]
    assert (exact["match"], exact["exercise_name"]) == ("catalog", "Barbell Bench Press")
    assert (exact["target_load_kg"], exact["loading_convention"]) == (100, "total")
    assert (unclear["match"], unclear["exercise_id"]) == ("uncertain", None)
    assert 1 <= len(unclear["candidates"]) <= 3 and (unclear["rep_min"], unclear["rep_max"]) == (
        8,
        10,
    )
    assert (unknown["match"], unknown["candidates"]) == ("unrecognized", [])
    assert (muscle["match"], muscle["muscle"]) == ("muscle", "shoulders")
    assert (found["ready"], found["issues"]) == (False, [])

    choices = [
        {"name": "Dumbbell Press", "exercise_id": exercises["Flat Dumbbell Bench Press"]},
        {"name": "ZZZ qqq", "exercise_id": exercises["Barbell Bench Press"]},
    ]
    found = parse(client, text, names=choices)
    chosen = found["modules"][0]["items"][1]
    assert chosen["exercise_name"] == "Flat Dumbbell Bench Press"
    assert chosen["loading_convention"] == "per_hand"
    # Only now it shows that two names are one exercise.
    assert [(item["code"], item["line"]) for item in found["issues"]] == [("repeated_exercise", 4)]
    assert found["ready"] is False
    assert client.get(f"{API}/plans").json() == []
    unknown_id = "00000000-0000-4000-8000-000000000000"
    refused = client.post(
        f"{API}/plans/parse",
        json={"text": "A:\nzzz", "names": [{"name": "zzz", "exercise_id": unknown_id}]},
    )
    assert refused.status_code == 404


def test_a_remembered_name_and_a_body_weight_exercise(
    client: TestClient, other_client: TestClient, exercises: dict[str, str]
) -> None:
    imported = client.post(
        f"{API}/notebook/import",
        json={
            "text": "1.06\nmoja sztanga 80x8",
            "year": 2026,
            "today": "2026-06-02",
            "names": [
                {
                    "name": "moja sztanga",
                    "exercise_id": exercises["Barbell Bench Press"],
                    "remember": True,
                }
            ],
        },
    )
    assert imported.status_code == 201, imported.text
    found = parse(client, "A:\nMoja sztanga 3x\nPull-Up target 10\nB:\nlats")
    assert found["modules"][0]["items"][0]["match"] == "personal_alias"
    # The name is remembered for its owner only.
    foreign = parse(other_client, "A:\nMoja sztanga 3x")
    assert foreign["modules"][0]["items"][0]["exercise_id"] is None
    assert [(item["code"], item["line"], item["severity"]) for item in found["issues"]] == [
        ("load_for_bodyweight", 3, "error")
    ]


def test_no_load_at_all_is_no_target(client: TestClient, exercises: dict[str, str]) -> None:
    text = "A:\nBarbell Bench Press 3x5-8 target 0\nWeighted Pull-Up 3x5-8 target 0\nchest"
    found = parse(client, text)
    assert [(item["code"], item["line"], item["severity"]) for item in found["issues"]] == [
        ("load_zero", 2, "error")
    ]
    assert found["ready"] is False


def test_the_text_of_a_saved_plan_makes_the_same_plan(
    client: TestClient, exercises: dict[str, str]
) -> None:
    pending = client.post(f"{API}/exercise-requests", json={"name": "Squat 5x5"}).json()["id"]
    bench = exercises["Barbell Bench Press"]
    content = {
        "name": "Synthetic plan",
        "order": ["A", "B", "A", "C"],
        "modules": [
            {
                "label": "A",
                "name": "Bench day",
                "items": [
                    {"exercise_id": bench, "sets": 4, "rep_min": 5, "rep_max": 8}
                    | {"target_load_kg": 102.5, "target_by": "2027-03-31"},
                    {"exercise_id": pending, "rep_min": 5, "rep_max": 8},
                ],
            },
            {"label": "B", "items": [{"muscle": "traps_neck", "sets": 3}]},
            {"label": "C", "items": [{"muscle": "back"}, {"exercise_id": bench}]},
        ],
    }
    saved = client.post(f"{API}/plans", json=content).json()
    text = client.get(f"{API}/plans/{saved['id']}/text").json()["text"]
    assert text == (
        "Plan: Synthetic plan\nOrder: A, B, A, C\n\nA: Bench day\n"
        'Barbell Bench Press 4x5-8 target 102.5 by 2027-03-31\n"Squat 5x5" 5-8\n\n'
        "B:\ntraps 3x\n\nC:\nback\nBarbell Bench Press\n"
    )
    found = parse(client, text)
    assert found["ready"] is True
    fields = client.get("/openapi.json").json()["components"]["schemas"]["PlanItemInput"]
    again = client.post(
        f"{API}/plans",
        json={
            "name": found["name"],
            "order": found["order"],
            "modules": [
                {"label": module["label"], "name": module["name"]}
                | {
                    "items": [
                        {name: item[name] for name in fields["properties"]}
                        for item in module["items"]
                    ]
                }
                for module in found["modules"]
            ],
        },
    )
    assert again.status_code == 201, again.text
    assert (again.json()["modules"], again.json()["order"]) == (saved["modules"], saved["order"])


def test_name_keys_fold_polish_letters() -> None:
    assert personal_name_key("Tył uda") == "tyl uda" and "tyl uda" in MUSCLE_KEYS
