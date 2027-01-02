"""The calendar of a year (docs/plans/year-calendar.md). Synthetic data only.

Every month of the demo is compared with Month summary and Training history. Then come the cases.
"""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from test_month_summary import DEMO_END, DEMO_MONTHS, LATER, demo, exercises, get, log, month
from test_own_plans_api import BENCH, ROW, send

__all__ = ["demo", "exercises"]


def year(client: TestClient, number: int | None = None, as_of: str = LATER) -> dict:
    return get(client, "/analytics/year", as_of=as_of, **({"year": number} if number else {}))


def run(client: TestClient, day: str) -> None:
    send(client, "POST", "/cardio", {"kind": "run", "performed_on": day, "duration_s": 1800}, 201)


def triples(found: dict) -> dict[str, tuple[int, int, int]]:
    return {x["day"]: (x["workouts"], x["sets"], x["cardio"]) for x in found["days"]}


@pytest.mark.parametrize("name", DEMO_MONTHS)
def test_every_month_of_the_demo_agrees_with_month_summary(demo: TestClient, name: str) -> None:
    for as_of in {LATER, DEMO_END} if name == DEMO_MONTHS[-1] else {LATER}:
        found, summary = year(demo, 2026, as_of), month(demo, name, as_of)
        [mine] = [item for item in found["months"] if item["month"] == name]
        assert mine == {
            "month": name,
            "workouts": summary["workouts"]["current"],
            "weeks": summary["weeks"]["current"],
            "sets": summary["sets"]["current"],
            "cardio": sum(item["current"]["entries"] for item in summary["cardio"]),
        }
        days = [item for item in found["days"] if item["day"].startswith(name)]
        for key in ("workouts", "sets", "cardio"):
            assert sum(item[key] for item in days) == mine[key]
        assert mine["workouts"] > 0


def test_every_day_of_the_demo_agrees_with_training_history(demo: TestClient) -> None:
    found = year(demo, 2026)
    done = [item for item in get(demo, "/workouts") if item["status"] == "completed"]
    runs = get(demo, "/cardio")
    day = date(2026, 1, 1)
    shown = triples(found)
    while day.year == 2026:
        workouts = sum(item["performed_on"] == str(day) for item in done)
        cardio = sum(item["performed_on"] == str(day) for item in runs)
        assert shown.get(str(day), (0, 0, 0))[::2] == (workouts, cardio)
        assert (str(day) in shown) is bool(workouts or cardio)
        day += timedelta(days=1)
    weeks = {date.fromisoformat(item["performed_on"]).isocalendar()[:2] for item in done}
    assert found["totals"]["weeks"] == len(weeks)
    for key in ("workouts", "sets", "cardio"):
        assert found["totals"][key] == sum(item[key] for item in found["months"])
    assert found["lighter_weeks"] == []


def test_two_workouts_of_one_day_and_cardio_are_one_cell(client, exercises) -> None:
    log(client, "2026-05-05", [(exercises[BENCH], 80, 6)], sets=3)
    log(client, "2026-05-05", [(exercises[ROW], 60, 8)], sets=4)
    run(client, "2026-05-05")
    run(client, "2026-05-06")
    found = year(client)
    assert triples(found) == {"2026-05-05": (2, 7, 1), "2026-05-06": (0, 0, 1)}
    assert found["totals"] == {"workouts": 2, "weeks": 1, "sets": 7, "cardio": 2}


def test_only_counted_sets_of_completed_workouts(client, exercises) -> None:
    one = {"set_type": "working", "status": "completed", "weight_kg": 60, "repetitions": 8}
    sets = [one | {"set_type": "warm_up"}, one, one | {"status": "failed", "repetitions": 0}]
    for status, day in (("completed", "2026-05-05"), ("draft", "2026-05-06")):
        entry = {"exercise_id": exercises[BENCH], "loading_convention": "total"} | {
            "execution": "bilateral",
            "sets": sets,
        }
        body = {"title": "Synthetic", "performed_on": day, "status": status, "exercises": [entry]}
        send(client, "POST", "/workouts", body, 201)
    assert triples(year(client)) == {"2026-05-05": (1, 1, 0)}


def test_a_leap_day_has_its_cell_and_its_month(client, exercises) -> None:
    log(client, "2028-02-29", [(exercises[BENCH], 80, 6)])
    found = year(client, as_of="2029-01-01")
    assert (found["year"], found["until"]) == (2028, "2028-12-31")
    assert triples(found) == {"2028-02-29": (1, 3, 0)}
    assert found["months"][1]["workouts"] == 1


def test_a_week_over_the_turn_of_the_year_counts_in_both(client, exercises) -> None:
    """28 December 2026 to 3 January 2027 is one week, and each year has its own days of it."""
    log(client, "2026-12-31", [(exercises[BENCH], 80, 6)])
    log(client, "2027-01-01", [(exercises[BENCH], 80, 6)])
    old, new = year(client, 2026), year(client)
    assert (list(triples(old)), list(triples(new))) == (["2026-12-31"], ["2027-01-01"])
    assert (old["totals"]["weeks"], new["totals"]["weeks"]) == (1, 1)
    assert old["years"] == new["years"] == [2026, 2027]
    assert (old["until"], new["until"]) == ("2026-12-31", LATER)
    assert [item["month"] for item in new["months"]] == ["2027-01"]


def test_years_without_anything_are_left_out(client, exercises) -> None:
    log(client, "2023-03-03", [(exercises[BENCH], 80, 6)])
    run(client, "2025-06-01")
    found = year(client)
    # Without a choice the newest year with something, not an empty one of today.
    assert (found["year"], found["years"]) == (2025, [2023, 2025])
    empty = year(client, 2024)
    assert (empty["days"], empty["years"]) == ([], [2023, 2025])
    assert empty["totals"] == {"workouts": 0, "weeks": 0, "sets": 0, "cardio": 0}
    assert len(empty["months"]) == 12


def test_an_empty_log_shows_this_year(client: TestClient) -> None:
    found = year(client)
    assert (found["year"], found["years"], found["days"]) == (2027, [], [])


def test_nothing_after_today_is_shown(client, exercises) -> None:
    log(client, "2027-01-05", [(exercises[BENCH], 80, 6)])
    log(client, "2027-01-06", [(exercises[BENCH], 80, 6)])
    assert list(triples(year(client))) == ["2027-01-05"]


@pytest.mark.parametrize("wrong", ["2028", "0", "10000", "abc"])
def test_a_year_that_cannot_be_shown_is_refused(client: TestClient, wrong: str) -> None:
    response = client.get("/api/v1/analytics/year", params={"year": wrong, "as_of": LATER})
    assert response.status_code == 422


def test_a_lighter_week_is_named_in_each_year_that_has_a_day_of_it(client: TestClient) -> None:
    week = {"starts_on": "2026-12-29", "ends_on": "2027-01-04"}
    send(client, "POST", "/lighter-weeks?as_of=2026-12-29", week)
    for number in (2026, 2027):
        [found] = year(client, number)["lighter_weeks"]
        assert (found["starts_on"], found["ends_on"]) == ("2026-12-29", "2027-01-04")


def test_another_owner_sees_nothing(client, other_client: TestClient, exercises) -> None:
    log(client, "2026-05-05", [(exercises[BENCH], 80, 6)])
    run(client, "2026-05-06")
    found = year(other_client, 2026)
    assert (found["days"], found["years"]) == ([], [])
