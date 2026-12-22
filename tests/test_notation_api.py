"""Quick entry API: POST /notation/sets parses one exercise and stores nothing."""

import re
from pathlib import Path

from ast_app.notation.issues import MESSAGES, IssueCode
from fastapi.testclient import TestClient

API = "/api/v1"


def read_sets(client: TestClient, text: str, convention: str = "total") -> dict:
    response = client.post(
        f"{API}/notation/sets", json={"text": text, "loading_convention": convention}
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_sets_are_returned_ready_for_the_workout_editor(client: TestClient) -> None:
    result = read_sets(client, "70, 75x9(!), 80x8.5(X)(belt)")
    assert result["has_errors"] is False
    assert result["issues"] == []
    assert result["sets"] == [
        {
            "set_type": "working",
            "status": "completed",
            "weight_kg": 70.0,
            "repetitions": 9,
            "rir": None,
            "muscular_failure": None,
            "notes": None,
            "start": 0,
            "end": 2,
        },
        {
            "set_type": "working",
            "status": "completed",
            "weight_kg": 75.0,
            "repetitions": 9,
            "rir": 1.0,
            "muscular_failure": None,
            "notes": None,
            "start": 4,
            "end": 11,
        },
        {
            "set_type": "working",
            "status": "completed",
            "weight_kg": 80.0,
            "repetitions": 8,
            "rir": 0.0,
            "muscular_failure": True,
            "notes": "8.5 reps; belt",
            "start": 13,
            "end": 28,
        },
    ]


def test_the_convention_changes_the_reading(client: TestClient) -> None:
    bodyweight = read_sets(client, "12, 10", "bodyweight")
    assert [(item["weight_kg"], item["repetitions"]) for item in bodyweight["sets"]] == [
        (None, 12),
        (None, 10),
    ]
    assisted = read_sets(client, "+14 x 8", "assistance")
    assert assisted["sets"][0]["weight_kg"] == 14.0
    refused = read_sets(client, "+14 x 8", "total")
    assert refused["has_errors"] is True


def test_errors_return_no_sets_and_explain_each_issue(client: TestClient) -> None:
    result = read_sets(client, "80x8, 72,5x8; 70, 75; 80x8(3)(!)")
    assert result["has_errors"] is True
    assert result["sets"] == []
    assert [(issue["code"], issue["token"], issue["severity"]) for issue in result["issues"]] == [
        ("ambiguous_decimal_comma", "72,5x8", "error"),
        ("weight_without_repetitions", "70", "error"),
        ("weight_without_repetitions", "75", "error"),
        ("count_with_effort", "80x8(3)(!)", "error"),
    ]
    first = result["issues"][1]
    assert first["message"] == MESSAGES[IssueCode.WEIGHT_WITHOUT_REPETITIONS]
    assert (first["start"], first["end"], first["line"], first["column"]) == (14, 16, None, None)


def test_invalid_requests_are_rejected(client: TestClient) -> None:
    for body in (
        {"text": "80x8", "loading_convention": "kilograms"},
        {"text": "80x8"},
        {"text": "8" * 4001, "loading_convention": "total"},
        {"text": "80x8", "loading_convention": "total", "extra": 1},
    ):
        assert client.post(f"{API}/notation/sets", json=body).status_code == 422


def test_the_frontend_knows_every_issue_code() -> None:
    types = (Path(__file__).resolve().parents[1] / "frontend" / "src" / "types.ts").read_text(
        encoding="utf-8"
    )
    listed = re.search(r"notationIssueCodes = \[(.*?)\] as const", types, re.S)
    assert listed is not None
    assert set(re.findall(r"'(\w+)'", listed.group(1))) == {code.value for code in IssueCode}


def test_reading_sets_stores_nothing(client: TestClient) -> None:
    before = client.get(f"{API}/workouts").json()
    read_sets(client, "80x8(3)")
    assert client.get(f"{API}/workouts").json() == before == []
