"""Muscle vocabulary, exercise assignments and the unmapped-label workflow (synthetic data)."""

from collections.abc import Callable

import pytest
from ast_app import muscles as muscle_module
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.models import Exercise
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

API = "/api/v1"
UNMAPPED = [
    {"label": "Serratus anterior", "role": "primary", "position": 1, "reason": "unrecognized"},
    {"label": "Shoulders", "role": "secondary", "position": 0, "reason": "ambiguous"},
]


def store_unmapped_labels(settings: Settings, exercise_id: str, labels: list[dict]) -> None:
    """Simulate labels that migration 0002 could not map."""
    engine = make_engine(settings)
    try:
        with Session(engine) as session, session.begin():
            session.get_one(Exercise, exercise_id).unmapped_muscle_labels = labels
    finally:
        engine.dispose()


def exercise_payload(**changes: object) -> dict:
    return {
        "canonical_name": "Synthetic Cable Fly",
        "category": "Strength",
        "movement_pattern": "Horizontal adduction",
        "equipment_type": "cable",
        "mechanics": "isolation",
        "execution": "bilateral",
        "loading_convention": "total",
        **changes,
    }


def test_vocabulary_lists_stable_slugs_with_groups_and_views(client: TestClient) -> None:
    response = client.get(f"{API}/muscles")
    assert response.status_code == 200
    vocabulary = response.json()
    assert len(vocabulary) == 21
    assert vocabulary[0] == {
        "slug": "pectorals",
        "name": "Pectorals",
        "group": "chest",
        "view": "front",
    }
    slugs = [muscle["slug"] for muscle in vocabulary]
    assert len(set(slugs)) == 21
    assert {"rotator_cuff", "hip_flexors", "spinal_erectors", "upper_back"} <= set(slugs)
    assert {muscle["view"] for muscle in vocabulary} == {"front", "back", "both"}


def test_seeded_exercises_use_vocabulary_assignments(bench: dict) -> None:
    assert bench["muscles"] == [
        {
            "muscle": "pectorals",
            "name": "Pectorals",
            "group": "chest",
            "role": "primary",
            "weight": 1.0,
        },
        {
            "muscle": "anterior_deltoids",
            "name": "Anterior deltoids",
            "group": "shoulders",
            "role": "secondary",
            "weight": 0.5,
        },
        {
            "muscle": "triceps",
            "name": "Triceps",
            "group": "arms",
            "role": "secondary",
            "weight": 0.5,
        },
    ]
    assert bench["unmapped_muscle_labels"] == []
    assert "primary_muscles" not in bench


def test_created_exercise_stores_default_and_custom_weights(client: TestClient) -> None:
    response = client.post(
        f"{API}/exercises",
        json=exercise_payload(
            muscles=[
                {"muscle": "pectorals", "role": "primary"},
                {"muscle": "anterior_deltoids", "role": "secondary", "weight": 0.25},
                {"muscle": "biceps", "role": "secondary", "weight": 1},
            ]
        ),
    )
    assert response.status_code == 201
    assert [
        (item["muscle"], item["role"], item["weight"]) for item in response.json()["muscles"]
    ] == [
        ("pectorals", "primary", 1.0),
        ("anterior_deltoids", "secondary", 0.25),
        ("biceps", "secondary", 1.0),
    ]


@pytest.mark.parametrize(
    ("muscles", "status"),
    [
        ([{"muscle": "serratus_anterior", "role": "primary"}], 422),
        ([{"muscle": "Pectorals", "role": "primary"}], 422),
        (
            [
                {"muscle": "pectorals", "role": "primary"},
                {"muscle": "pectorals", "role": "secondary"},
            ],
            422,
        ),
        ([{"muscle": "pectorals", "role": "tertiary"}], 422),
        ([{"muscle": "pectorals", "role": "primary", "weight": 0}], 422),
        ([{"muscle": "pectorals", "role": "primary", "weight": 1.5}], 422),
        ([{"muscle": "pectorals", "role": "primary", "weight": "0.5"}], 422),
        ([{"muscle": "pectorals", "role": "primary", "activation": 0.8}], 422),
    ],
)
def test_invalid_assignments_are_rejected_without_changes(
    client: TestClient, muscles: list[dict], status: int
) -> None:
    response = client.post(f"{API}/exercises", json=exercise_payload(muscles=muscles))
    assert response.status_code == status
    assert client.get(f"{API}/exercises", params={"q": "Synthetic Cable Fly"}).json() == []


def test_unknown_vocabulary_slug_names_the_muscle(client: TestClient) -> None:
    response = client.post(
        f"{API}/exercises",
        json=exercise_payload(muscles=[{"muscle": "serratus_anterior", "role": "primary"}]),
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "Unknown muscle: serratus_anterior."


def test_replacing_assignments_updates_roles_and_weights_in_place(
    client: TestClient, bench: dict
) -> None:
    url = f"{API}/exercises/{bench['id']}/muscles"
    response = client.put(
        url,
        json={
            "muscles": [
                {"muscle": "pectorals", "role": "primary"},
                {"muscle": "triceps", "role": "primary", "weight": 0.75},
                {"muscle": "lateral_deltoids", "role": "secondary"},
            ]
        },
    )
    assert response.status_code == 200
    expected = [
        ("pectorals", "primary", 1.0),
        ("triceps", "primary", 0.75),
        ("lateral_deltoids", "secondary", 0.5),
    ]
    assert [
        (item["muscle"], item["role"], item["weight"]) for item in response.json()["muscles"]
    ] == expected
    listed = client.get(f"{API}/exercises", params={"q": "Barbell Bench Press"}).json()[0]
    assert [
        (item["muscle"], item["role"], item["weight"]) for item in listed["muscles"]
    ] == expected

    cleared = client.put(url, json={"muscles": []})
    assert cleared.status_code == 200 and cleared.json()["muscles"] == []


def test_assignment_update_rejects_unknown_muscles_and_merged_exercises(
    client: TestClient, bench: dict
) -> None:
    url = f"{API}/exercises/{bench['id']}/muscles"
    rejected = client.put(url, json={"muscles": [{"muscle": "obliques", "role": "primary"}]})
    assert rejected.status_code == 422
    current = client.get(f"{API}/exercises", params={"q": "Barbell Bench Press"}).json()[0]
    assert current["muscles"] == bench["muscles"]
    missing = client.put(
        f"{API}/exercises/00000000-0000-4000-8000-000000000999/muscles", json={"muscles": []}
    )
    assert missing.status_code == 404


def test_unmapped_labels_are_listed_kept_and_reviewed(
    client: TestClient, settings: Settings, bench: dict, capsys: pytest.CaptureFixture[str]
) -> None:
    store_unmapped_labels(settings, bench["id"], UNMAPPED)
    url = f"{API}/exercises/{bench['id']}/muscles"
    listed = client.get(f"{API}/exercises", params={"q": "Barbell Bench Press"}).json()[0]
    assert listed["unmapped_muscle_labels"] == [
        {"label": "Serratus anterior", "role": "primary", "reason": "unrecognized"},
        {"label": "Shoulders", "role": "secondary", "reason": "ambiguous"},
    ]

    engine = make_engine(settings)
    try:
        with Session(engine) as session:
            report = muscle_module.unmapped_report(session)
    finally:
        engine.dispose()
    assert report == [
        f"Barbell Bench Press ({bench['id']}) · primary · 'Serratus anterior' · unrecognized",
        f"Barbell Bench Press ({bench['id']}) · secondary · 'Shoulders' · ambiguous",
    ]

    # Omitting the list keeps every unmapped label while assignments change.
    kept = client.put(url, json={"muscles": [{"muscle": "pectorals", "role": "primary"}]})
    assert kept.status_code == 200
    assert len(kept.json()["unmapped_muscle_labels"]) == 2

    # Free-text labels cannot be added through the review endpoint.
    invented = client.put(
        url,
        json={
            "muscles": [],
            "unmapped_muscle_labels": [{"label": "Obliques", "role": "secondary"}],
        },
    )
    assert invented.status_code == 422
    wrong_role = client.put(
        url,
        json={
            "muscles": [],
            "unmapped_muscle_labels": [{"label": "Shoulders", "role": "primary"}],
        },
    )
    assert wrong_role.status_code == 422

    # Assigning the deltoid heads resolves "Shoulders"; the other label stays for review.
    reviewed = client.put(
        url,
        json={
            "muscles": [
                {"muscle": "pectorals", "role": "primary"},
                {"muscle": "anterior_deltoids", "role": "secondary"},
                {"muscle": "lateral_deltoids", "role": "secondary", "weight": 0.25},
            ],
            "unmapped_muscle_labels": [{"label": "Serratus anterior", "role": "primary"}],
        },
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["unmapped_muscle_labels"] == [
        {"label": "Serratus anterior", "role": "primary", "reason": "unrecognized"}
    ]

    resolved = client.put(url, json={"muscles": [], "unmapped_muscle_labels": []})
    assert resolved.status_code == 200
    assert resolved.json()["unmapped_muscle_labels"] == []


def test_repeated_unmapped_labels_are_dismissed_one_at_a_time(
    client: TestClient, settings: Settings, bench: dict
) -> None:
    shoulders = {"label": "Shoulders", "role": "secondary", "reason": "ambiguous"}
    store_unmapped_labels(
        settings,
        bench["id"],
        [{**shoulders, "position": 0}, {**shoulders, "position": 1}],
    )
    url = f"{API}/exercises/{bench['id']}/muscles"
    reference = {"label": "Shoulders", "role": "secondary"}
    # Three references cannot keep two stored copies.
    too_many = client.put(url, json={"muscles": [], "unmapped_muscle_labels": [reference] * 3})
    assert too_many.status_code == 422

    one_dismissed = client.put(url, json={"muscles": [], "unmapped_muscle_labels": [reference]})
    assert one_dismissed.status_code == 200
    assert one_dismissed.json()["unmapped_muscle_labels"] == [shoulders]
    engine = make_engine(settings)
    try:
        with Session(engine) as session:
            stored = session.get_one(Exercise, bench["id"]).unmapped_muscle_labels
    finally:
        engine.dispose()
    assert stored == [{**shoulders, "position": 0}]


def test_review_command_reports_pending_and_resolved_labels(
    settings: Settings,
    bench: dict,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("AST_DATABASE_URL", settings.database_url)
    store_unmapped_labels(settings, bench["id"], UNMAPPED[:1])
    muscle_module.main()
    output = capsys.readouterr().out
    assert output.startswith("Unmapped muscle labels awaiting review: 1\n")
    assert "'Serratus anterior' · unrecognized" in output

    store_unmapped_labels(settings, bench["id"], [])
    muscle_module.main()
    assert capsys.readouterr().out == "No unmapped muscle labels await review.\n"


def test_seed_is_idempotent_for_assignments(
    client: TestClient, bench: dict, run_seed: Callable[[], int]
) -> None:
    assert run_seed() == 0
    again = client.get(f"{API}/exercises", params={"q": "Barbell Bench Press"}).json()[0]
    assert again["muscles"] == bench["muscles"]
