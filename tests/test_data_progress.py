"""The counts of data for the stages that wait for it (docs/ROADMAP.md). Synthetic data only."""

import re
from collections.abc import Callable
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

import pytest
from ast_app.config import Settings
from ast_app.data_progress import BREAK_DAYS, NEEDED, RIR_SHARE, DataCount, count_data
from ast_app.database import make_engine
from ast_app.models import PlanProposal
from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session

API = "/api/v1"
MONDAY = date(2026, 11, 2)
COMPLETE = {"sleep_hours": 7, "energy": 3, "soreness": 2}


def progress(client: TestClient) -> dict[str, int]:
    response = client.get(f"{API}/data-progress")
    assert response.status_code == 200, response.text
    counts = response.json()["counts"]
    assert [item["key"] for item in counts] == list(DataCount)
    for item in counts:
        assert item["needed"] == NEEDED[DataCount(item["key"])]
        assert item["missing"] == max(0, item["needed"] - item["recorded"])
    return {item["key"]: item["recorded"] for item in counts}


@pytest.fixture
def log(bench: dict) -> Callable[..., dict]:
    def create(
        client: TestClient,
        day: date,
        rirs: list[float | None],
        *,
        readiness: dict | None = None,
        status: str = "completed",
        **changes: object,
    ) -> dict:
        response = client.post(
            f"{API}/workouts",
            json={
                "title": f"Synthetic {day.isoformat()}",
                "performed_on": day.isoformat(),
                "status": status,
                "readiness": readiness,
                "exercises": [
                    {
                        "exercise_id": bench["id"],
                        "loading_convention": "total",
                        "execution": "bilateral",
                        "sets": [
                            {
                                "set_type": "working",
                                "status": "completed",
                                "weight_kg": 60,
                                "repetitions": 8,
                                "rir": rir,
                            }
                            | changes
                            for rir in rirs
                        ],
                    }
                ],
            },
        )
        assert response.status_code == 201, response.text
        return response.json()

    return create


def test_nothing_is_recorded_at_first(client: TestClient) -> None:
    assert set(progress(client).values()) == {0}
    assert client.get(f"{API}/data-progress").json()["proposal_profile"] == "hybrid"


def test_a_workout_with_rir_needs_it_in_four_of_five_completed_working_sets(
    client: TestClient, log: Callable[..., dict]
) -> None:
    log(client, MONDAY, [2, 2, 2, 0, None])  # 80%, and RIR 0 is a value.
    log(client, MONDAY, [2, 2, None])  # 67%
    log(client, MONDAY, [2, 2], status="draft")
    log(client, MONDAY, [2, 2], set_type="warm_up")
    log(client, MONDAY, [2], status="completed", set_type="drop")
    log(client, MONDAY + timedelta(days=6), [1], set_type="amrap")  # Sunday of the same week.
    log(client, MONDAY + timedelta(days=7), [1])
    counts = progress(client)
    assert (counts["rir_workouts"], counts["rir_weeks"]) == (3, 2)
    assert counts["readiness_workouts"] == 0


def test_readiness_needs_all_three_values_and_is_split_at_the_own_median(
    client: TestClient, log: Callable[..., dict]
) -> None:
    for number, energy in enumerate((2, 3, 3, 4, 5)):
        rir = [2] if number < 2 else [None]
        log(client, MONDAY, rir, readiness=COMPLETE | {"energy": energy})
    log(client, MONDAY, [2], readiness={"sleep_hours": 7, "energy": 1})
    log(client, MONDAY, [2], readiness=COMPLETE, status="draft")
    counts = progress(client)
    assert (counts["readiness_workouts"], counts["readiness_with_rir"]) == (5, 2)
    assert (counts["energy_below_median"], counts["energy_above_median"]) == (1, 2)


def test_an_even_number_of_entries_has_a_median_between_two() -> None:
    counts = count_data({}, {"a": 2, "b": 2, "c": 3, "d": 5}, 0, 0)
    assert counts[DataCount.ENERGY_BELOW_MEDIAN] == counts[DataCount.ENERGY_ABOVE_MEDIAN] == 2


def test_only_accepted_proposals_with_a_workout_after_them_count_for_one_profile(
    client: TestClient, settings: Settings, log: Callable[..., dict]
) -> None:
    def save(day: date, *, accept: bool) -> str:
        response = client.post(
            f"{API}/planning/proposals", json={"as_of": day.isoformat(), "accept": accept}
        )
        assert response.status_code == 201, response.text
        proposal = response.json()["id"]
        engine = make_engine(settings)
        try:
            with Session(engine) as session, session.begin():
                saved = datetime.combine(day, time(12)).astimezone(UTC)
                session.execute(
                    update(PlanProposal).where(PlanProposal.id == proposal).values(created_at=saved)
                )
        finally:
            engine.dispose()
        return proposal

    def use(profile: str) -> None:
        response = client.put(f"{API}/settings/profile", json={"profile": profile})
        assert response.status_code == 200, response.text

    def state() -> tuple[int, str]:
        shown = client.get(f"{API}/data-progress").json()
        found = {item["key"]: item["recorded"] for item in shown["counts"]}
        return found["proposals_with_outcome"], shown["proposal_profile"]

    log(client, MONDAY, [2])
    save(MONDAY + timedelta(days=2), accept=True)
    assert state() == (0, "hybrid")  # It still waits for its workout.
    log(client, MONDAY + timedelta(days=2), [2])
    assert state() == (1, "hybrid")
    save(MONDAY + timedelta(days=4), accept=False)
    log(client, MONDAY + timedelta(days=4), [2])
    assert state() == (1, "hybrid")  # Saved, but never accepted.
    use("strength")
    assert state() == (1, "hybrid")
    save(MONDAY + timedelta(days=6), accept=True)
    log(client, MONDAY + timedelta(days=6), [2])
    assert state() == (1, "strength")  # As many with each: the profile in use.
    save(MONDAY + timedelta(days=8), accept=True)
    log(client, MONDAY + timedelta(days=8), [2])
    use("hybrid")
    assert state() == (2, "strength")


def test_another_owner_has_counts_of_their_own(
    client: TestClient, other_client: TestClient, log: Callable[..., dict]
) -> None:
    log(client, MONDAY, [2], readiness=COMPLETE)
    before = progress(client)
    assert (before["rir_workouts"], before["readiness_workouts"]) == (1, 1)
    assert set(progress(other_client).values()) == {0}
    log(other_client, MONDAY + timedelta(days=7), [2], readiness=COMPLETE)
    assert progress(client) == before


def test_the_needed_numbers_are_those_of_the_roadmap() -> None:
    roadmap = (Path(__file__).resolve().parents[1] / "docs" / "ROADMAP.md").read_text("utf-8")
    needed = {key.value: value for key, value in NEEDED.items()}
    for pattern in (
        r"\*\*{rir_workouts} workouts with RIR, over at least {rir_weeks} weeks\*\*",
        r"\*\*{readiness_workouts} workouts with sleep, energy and soreness entered\*\*, "
        r"{readiness_with_rir} of them also with RIR, with at least {energy_below_median} below "
        r"and {energy_above_median} above the own median of energy",
        r"\*\*{proposals_with_outcome} accepted proposals, each compared with its workout\*\*",
        r"\*\*{lighter_weeks_or_breaks} lighter weeks or breaks of at least "
        rf"{BREAK_DAYS} days\*\*",
    ):
        assert re.search(pattern.format(**needed), roadmap), pattern
    assert f"at least {RIR_SHARE}% of the completed working sets" in roadmap
