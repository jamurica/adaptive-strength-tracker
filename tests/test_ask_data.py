"""The trial "Ask your data" (research/ask-your-data-protocol.md). Synthetic data only, no model."""

import sys
from datetime import date
from pathlib import Path

import pytest
from ast_app.config import Settings
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

from ask_data.answers import Answers  # noqa: E402
from ask_data.local_model import NONE, LocalModel  # noqa: E402
from ask_data.names import Catalog  # noqa: E402
from ask_data.outcome import Asked, Query  # noqa: E402
from ask_data.periods import read_periods  # noqa: E402
from ask_data.rules import Rules  # noqa: E402
from ask_data.run import open_read_only, read_catalog  # noqa: E402
from ask_data.score import Question, measures, read_questions, verdict  # noqa: E402
from ast_app.identity import LOCAL_USER_ID  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import OperationalError  # noqa: E402

TODAY = date(2026, 12, 16)
API = "/api/v1"


@pytest.fixture
def catalog(demo_database: Path) -> Catalog:
    with open_read_only(demo_database) as session:
        return read_catalog(session, LOCAL_USER_ID)


@pytest.mark.parametrize(
    ("question", "days"),
    [
        ("od października", ["2026-10-01", "2026-12-16"]),
        ("w listopadzie", ["2026-11-01", "2026-11-30"]),
        ("in December", ["2026-12-01", "2026-12-16"]),
        ("in January", ["2026-01-01", "2026-01-31"]),
        ("this week", ["2026-12-14", "2026-12-16"]),
        ("w zeszłym tygodniu", ["2026-12-07", "2026-12-13"]),
        ("last month", ["2026-11-01", "2026-11-30"]),
        ("the past month", ["2026-11-17", "2026-12-16"]),
        ("w ostatnim miesiącu", ["2026-11-17", "2026-12-16"]),
        ("ostatnie 3 miesiące", ["2026-09-17", "2026-12-16"]),
        ("the last 10 days", ["2026-12-07", "2026-12-16"]),
        ("od 10 listopada", ["2026-11-10", "2026-12-16"]),
        ("from September to November", ["2026-09-01", "2026-11-30"]),
        ("wczoraj", ["2026-12-15", "2026-12-15"]),
        ("last year", ["2025-01-01", "2025-12-31"]),
        ("w 2026 roku", ["2026-01-01", "2026-12-16"]),
        ("ostatnie 6 tygodni w pażdzierniku?", None),
        ("od początku", None),
        ("How may I ask", None),
    ],
)
def test_the_days_follow_the_table_of_the_protocol(question: str, days: list | None) -> None:
    found = read_periods(question, TODAY)
    if days is None:
        assert len(found.periods) != 1
    else:
        assert [[item.isoformat() for item in period] for period in found.periods] == [days]
    assert not found.unclear


@pytest.mark.parametrize(
    "question",
    ["od wakacji", "since Christmas", "kilka tygodni, ostatnie kilka tygodni", "od wtorku"],
)
def test_a_time_outside_the_table_is_unclear(question: str) -> None:
    assert read_periods(question, TODAY).unclear


def test_every_name_of_the_catalog_is_its_exercise(catalog: Catalog) -> None:
    from ask_data.words import tokens

    for name, others in catalog.names.items():
        for other in (name, *others):
            assert catalog.meant(tokens(other))[0] == name, other


def test_the_rules_read_the_working_questions(catalog: Catalog) -> None:
    questions = read_questions(ROOT / "research" / "ask_data" / "working.jsonl")
    assert len(questions) == 60
    rules = Rules(catalog)
    outcomes = [rules.understand(item.text, TODAY).as_dict() for item in questions]
    wrong = [
        item.text
        for item, outcome in zip(questions, outcomes, strict=True)
        if verdict(item, outcome) != "right"
    ]
    assert wrong == []


@pytest.mark.parametrize(
    ("question", "choice"),
    [
        # The question names nothing of the sort, or several exercises.
        ("hammies this month?", {"query": "exercise_progress", "exercise": "Barbell Curl"}),
        ("How is my curl going?", {"query": "exercise_progress", "exercise": "Barbell Curl"}),
        ("incline press since May", {"query": "exercise_progress", "exercise": "Barbell Deadlift"}),
        # Something is named and left out.
        ("Ile serii na plecy?", {"query": "training_summary"}),
        ("How far did I run?", {"query": "cardio_summary"}),
        ("How is it going?", {"query": "exercise_progress"}),
        ("deadlift since the holidays", {"query": "exercise_progress", "exercise": "Barbell Deadlift"}),
        ("compare October", {"query": "compare_periods"}),
    ],
)  # fmt: skip
def test_the_checks_after_a_model_only_refuse(
    catalog: Catalog, question: str, choice: dict
) -> None:
    fields = ("query", "reason", "exercise", "muscle", "cardio", "measurement")
    chosen = {name: choice.get(name, NONE) for name in fields}
    assert LocalModel("none", catalog).checked(question, chosen, TODAY).refuse is not None


def test_a_model_can_only_write_names_from_the_lists(catalog: Catalog) -> None:
    schema = LocalModel("none", catalog).schema
    assert schema["additionalProperties"] is False
    for values in schema["properties"].values():
        assert set(values) == {"enum"}
        assert not any(letter.isdigit() for value in values["enum"] for letter in value)


def test_the_measures_count_a_wrong_answer_apart_from_a_wrong_refusal() -> None:
    asked = Question("1", "pl", (), "", ({"query": "goals"},))
    refused = Question("2", "en", (), "", ({"refuse": "advice"},))
    assert verdict(asked, {"query": "goals"}) == "right"
    assert verdict(asked, {"refuse": "unclear"}) == "wrong_refusal"
    assert verdict(asked, {"query": "training_summary"}) == "wrong_answer"
    assert verdict(refused, {"refuse": "unclear"}) == "right"
    assert verdict(refused, {"query": "goals"}) == "wrong_answer"
    rows = [
        {"outcome": {"query": "goals"}, "seconds": 1},
        {"outcome": {"query": "goals"}, "seconds": 9},
    ]
    found = measures([asked, refused], rows)
    assert (found["right"]["percent"], found["wrong_answers"]["hits"]) == (50, 1)
    assert found["right_refusals"]["hits"] == 0
    assert found["meets"]["median_seconds"] is True


def test_the_demo_is_only_read(demo_database: Path) -> None:
    with open_read_only(demo_database) as session, pytest.raises(OperationalError):
        session.execute(text("DELETE FROM workouts"))


def test_the_answers_agree_with_the_pages(demo_database: Path, client_factory) -> None:
    client: TestClient = client_factory(
        Settings(database_url=f"sqlite:///{demo_database.as_posix()}")
    )

    def get(path: str, **params: object) -> dict | list:
        response = client.get(f"{API}{path}", params=params)
        assert response.status_code == 200, response.text
        return response.json()

    month = get("/analytics/month", month="2026-11", as_of="2027-01-05")
    november = date(2026, 11, 1), date(2026, 11, 30)
    october = date(2026, 10, 1), date(2026, 10, 31)
    ids = {item["canonical_name"]: item["id"] for item in get("/exercises", limit=200)}
    with open_read_only(demo_database) as session:
        answers = Answers(session, Settings(_env_file=None), LOCAL_USER_ID, TODAY)

        def facts(query: Query, **more: object) -> dict:
            return answers.answer(Asked(query=query, **more)).facts

        training = {name: month[name]["current"] for name in ("workouts", "weeks", "sets")}
        assert facts(Query.TRAINING, period=november) == training
        pair = facts(Query.COMPARE, period=november, other_period=october)
        assert pair["later"] == training
        assert pair["earlier"]["sets"] == month["sets"]["previous"]

        [pectorals] = [item for item in month["muscles"] if item["muscle"] == "pectorals"]
        found = facts(Query.MUSCLE, muscle="chest", period=november)["muscles"]
        assert found == {
            "Pectorals": (pectorals["current_weighted_sets"], pectorals["current_direct_sets"])
        }

        records = {
            item["group"]["exercise_name"]: next(
                (record["value"] for record in item["records"] if record["metric"] == "weight"),
                None,
            )
            for item in month["records"]
            if any(record["kind"] == "measured" for record in item["records"])
        }
        assert facts(Query.NEW_RECORDS, period=november) == records

        squat = "Barbell Back Squat"
        [page] = get(f"/exercises/{ids[squat]}/records", as_of=TODAY.isoformat())["groups"]
        values = {record["metric"]: record["value"] for record in page["records"]}
        [mine] = facts(Query.RECORDS, exercise=squat)["groups"]
        assert mine == {"heaviest load": values["weight"], "estimated 1RM": values["raw_e1rm"]}

        [bests] = get(f"/exercises/{ids[squat]}/session-bests", as_of="2026-11-30")["groups"]
        sessions = [item for item in bests["sessions"] if item["performed_on"] >= "2026-11-01"]
        sessions.sort(key=lambda item: item["performed_on"])
        [progress] = facts(Query.PROGRESS, exercise=squat, period=november)["groups"]
        assert progress["workouts"] == len(sessions)
        assert progress["heaviest"] == max(item["best_load"]["value_kg"] for item in sessions)
        ends = [sessions[0], sessions[-1]]
        assert progress["estimates"] == [item["best_raw_e1rm"]["value_kg"] for item in ends]

        runs = [item for item in get("/cardio") if item["kind"] == "run"]
        assert facts(Query.CARDIO, cardio="run")["distance_m"] == sum(
            item["distance_m"] or 0 for item in runs
        )
        assert facts(Query.LAST, cardio="run")["last"] == max(item["performed_on"] for item in runs)
        done = [item["performed_on"] for item in get("/workouts") if item["status"] == "completed"]
        assert facts(Query.LAST)["last"] == max(item for item in done if item <= TODAY.isoformat())

        masses = sorted(
            (item["measured_on"], item["body_mass_kg"])
            for item in get("/body-measurements")
            if item["body_mass_kg"] is not None
        )
        assert facts(Query.BODY, measurement="body_mass")["values"] == [masses[0][1], masses[-1][1]]
        active = [
            item for item in get("/goals", as_of=TODAY.isoformat()) if item["status"] == "active"
        ]
        assert len(facts(Query.GOALS)["goals"]) == len(active)
