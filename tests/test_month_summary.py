"""The summary of a month (docs/plans/month-summary.md). Synthetic data only.

The first part compares every number with the page it comes from, for every month of the demo. The
second part has the cases: empty, only cardio, one workout, turn of the year and the like.
"""

import re
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from ast_app.analytics.months import Month, month_periods, weeks_with
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.models import TrainingPlan
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_own_plans_api import BENCH, CURL, PULL_UP, ROW, SQUAT, line, send

API = "/api/v1"
# The demo ends on 2026-12-16, so its December is not over on that day and is over in January.
DEMO_END = "2026-12-16"
LATER = "2027-01-05"
DEMO_MONTHS = ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"]
ESTIMATED = {"raw_e1rm", "rir_adjusted_e1rm"}
NEVER_SAID = re.compile(
    r"declin|loss|drop|worse|weaker|poor|great|good|bad|should|improve|progress|try to|forecast",
    re.I,
)


def get(client: TestClient, path: str, **params: object) -> dict:
    response = client.get(f"{API}{path}", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def month(client: TestClient, name: str | None = None, as_of: str = LATER) -> dict:
    return get(client, "/analytics/month", as_of=as_of, **({"month": name} if name else {}))


# --- the calendar -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "today", "previous", "current", "finished"),
    [
        ("2026-12", "2027-01-01", ("2026-11-01", "2026-11-30"), ("2026-12-01", "2026-12-31"), True),
        # The last day of a month still belongs to an unfinished one.
        (
            "2026-12",
            "2026-12-31",
            ("2026-11-01", "2026-11-30"),
            ("2026-12-01", "2026-12-31"),
            False,
        ),
        (
            "2026-12",
            "2026-12-12",
            ("2026-11-01", "2026-11-12"),
            ("2026-12-01", "2026-12-12"),
            False,
        ),
        (
            "2027-01",
            "2027-01-01",
            ("2026-12-01", "2026-12-01"),
            ("2027-01-01", "2027-01-01"),
            False,
        ),
        ("2027-01", "2027-02-01", ("2026-12-01", "2026-12-31"), ("2027-01-01", "2027-01-31"), True),
        (
            "2028-03",
            "2028-03-30",
            ("2028-02-01", "2028-02-29"),
            ("2028-03-01", "2028-03-30"),
            False,
        ),
    ],
)
def test_the_days_that_stand_beside_each_other(
    name: str, today: str, previous: tuple, current: tuple, finished: bool
) -> None:
    found = month_periods(Month.parse(name), date.fromisoformat(today))
    assert (found.previous.start.isoformat(), found.previous.end.isoformat()) == previous
    assert (found.current.start.isoformat(), found.current.end.isoformat()) == current
    assert found.finished is finished


def test_a_week_counts_in_a_month_only_by_the_days_of_that_month() -> None:
    period = month_periods(Month(2026, 12), date(2027, 1, 5)).current
    # 30 November and 1 December are in one week, 28 December to 3 January in another.
    days = [date(2026, 11, 30), date(2026, 12, 1), date(2026, 12, 2), date(2027, 1, 1)]
    assert weeks_with(days, period) == 1
    assert weeks_with([*days, date(2026, 12, 31)], period) == 2


@pytest.mark.parametrize("wrong", ["2027-02", "2026-13", "2026-1", "abc", "0001-01"])
def test_a_month_that_cannot_be_shown_is_refused(client: TestClient, wrong: str) -> None:
    response = client.get(f"{API}/analytics/month", params={"month": wrong, "as_of": LATER})
    assert response.status_code == 422


# --- the numbers of the demo agree with their pages -------------------------------------------


@pytest.fixture
def demo(demo_database: Path, client_factory: Callable[[Settings], TestClient]) -> TestClient:
    return client_factory(Settings(database_url=f"sqlite:///{demo_database.as_posix()}"))


def in_period(day: str, period: dict) -> bool:
    return period["start"] <= day <= period["end"]


def group_id(group: dict) -> tuple:
    keys = ("exercise_id", "equipment_id", "loading_convention", "execution")
    return tuple(group[key] for key in keys)


def check_counts(client: TestClient, found: dict) -> None:
    """Training history, the weeks of the dashboard and Data for the next stages."""
    done = [item for item in get(client, "/workouts") if item["status"] == "completed"]
    for name, recorded in (("previous", "previous_recorded"), ("current", "recorded")):
        period = found[name]
        mine = [item for item in done if in_period(item["performed_on"], period)]
        assert found["workouts"][name] == len(mine)
        days = {date.fromisoformat(item["performed_on"]) for item in mine}
        assert found["weeks"][name] == len({day.isocalendar()[:2] for day in days})
        full = [get(client, f"/workouts/{item['id']}") for item in mine]
        sets = [
            item["rir"]
            for workout in full
            for exercise in workout["exercises"]
            for item in exercise["sets"]
            if item["set_type"] in ("working", "amrap") and item["status"] == "completed"
        ]
        ready = [workout["readiness"] or {} for workout in full]
        keys = ("sleep_hours", "energy", "soreness")
        assert found[recorded] == {
            "working_sets": len(sets),
            "with_rir": sum(rir is not None for rir in sets),
            "workouts": len(mine),
            "sleep": sum(item.get("sleep_hours") is not None for item in ready),
            "energy": sum(item.get("energy") is not None for item in ready),
            "soreness": sum(item.get("soreness") is not None for item in ready),
            "complete": sum(all(item.get(key) is not None for key in keys) for item in ready),
        }


def check_comparison(client: TestClient, found: dict) -> None:
    """Sets, muscles and the best estimates of Period comparison."""
    a, b = found["previous"], found["current"]
    page = get(
        client,
        "/analytics/period-comparison",
        a_start=a["start"],
        a_end=a["end"],
        b_start=b["start"],
        b_end=b["end"],
    )
    totals = page["totals"]
    assert (found["sets"]["previous"], found["sets"]["current"]) == (
        totals["a"]["sets"],
        totals["b"]["sets"],
    )
    assert found["unassigned_sets"] == totals["b"]["unassigned_sets"]
    trained = [item for item in page["muscles"] if item["a"]["sessions"] or item["b"]["sessions"]]
    assert [
        (
            item["muscle"],
            item["previous_direct_sets"],
            item["current_direct_sets"],
            item["previous_weighted_sets"],
            item["current_weighted_sets"],
        )
        for item in found["muscles"]
    ] == [
        (
            item["muscle"],
            item["a"]["direct_sets"],
            item["b"]["direct_sets"],
            item["a"]["weighted_sets"],
            item["b"]["weighted_sets"],
        )
        for item in trained
    ]
    for item in [found["workouts"], found["weeks"], found["sets"]]:
        change = item["difference"]
        assert (change is not None) is found["comparable"]
        assert change is None or change["value"] == item["current"] - item["previous"]

    if found["estimates"] is None:
        assert not found["finished"]
        return
    groups = {group_id(item["group"]): item for item in page["groups"]}
    spread = {
        group_id(item["group"]): item["stagnation"]
        for item in get(client, "/progression/next-session", as_of=b["end"])["groups"]
    }
    compared = 0
    for item in groups.values():
        compared += item["b"]["best_raw_e1rm"] is not None
    counts = found["estimates"]
    others = ("within_spread", "body_mass_only", "few_sessions", "spread_unknown")
    assert compared == len(counts["changes"]) + sum(counts[name] for name in others)
    assert counts["few_sessions"] == sum(
        item["b"]["best_raw_e1rm"] is not None
        and item["difference"]["best_raw_e1rm_kg"]["status"] != "ok"
        for item in groups.values()
    )
    sizes = [abs(item["change_pct"]) for item in counts["changes"]]
    assert sizes == sorted(sizes, reverse=True)
    for item in counts["changes"]:
        same = groups[group_id(item["group"])]
        assert item["previous"] == same["a"]["best_raw_e1rm"]
        assert item["current"] == same["b"]["best_raw_e1rm"]
        assert (item["previous_sessions"], item["current_sessions"]) == (
            same["a"]["raw_sessions"],
            same["b"]["raw_sessions"],
        )
        assert item["difference"] == same["difference"]["best_raw_e1rm_kg"]
        assert abs(item["change_pct"]) > item["spread_pct"] >= 2
        band = (spread.get(group_id(item["group"])) or {}).get("noise_band_pct")
        assert band is None or item["spread_pct"] == round(max(band, 2), 1)


def check_records(client: TestClient, found: dict) -> None:
    """The page of each exercise on the last day of the month."""
    period = found["current"]
    expected = {}
    for exercise in {item["exercise_id"] for item in all_groups(client)}:
        page = get(client, f"/exercises/{exercise}/records", as_of=period["end"])
        for item in page["groups"]:
            records = [
                record
                for record in item["records"]
                if record["previous"] is not None
                and not record["improvement_from_body_mass_only"]
                and in_period(record["performed_on"], period)
            ]
            if records:
                expected[group_id(item["group"])] = records
    assert {group_id(item["group"]): item["records"] for item in found["records"]} == expected


def all_groups(client: TestClient) -> list[dict]:
    return [
        item["group"]
        for item in get(client, "/analytics/muscle-volume", as_of=LATER, weeks=52)["load_groups"]
    ]


def check_cardio(client: TestClient, found: dict) -> None:
    entries = get(client, "/cardio")
    for item in found["cardio"]:
        for name in ("previous", "current"):
            mine = [
                entry
                for entry in entries
                if entry["kind"] == item["kind"] and in_period(entry["performed_on"], found[name])
            ]
            assert item[name] == {
                "entries": len(mine),
                "duration_s": sum(entry["duration_s"] or 0 for entry in mine),
                "distance_m": sum(entry["distance_m"] or 0 for entry in mine),
                "without_duration": sum(entry["duration_s"] is None for entry in mine),
                "without_distance": sum(entry["distance_m"] is None for entry in mine),
            }
    shown = sum(item["current"]["entries"] for item in found["cardio"])
    assert shown == sum(in_period(entry["performed_on"], found["current"]) for entry in entries)


@pytest.mark.parametrize("name", DEMO_MONTHS)
def test_every_number_of_a_demo_month_agrees_with_its_page(demo: TestClient, name: str) -> None:
    for as_of in {LATER, DEMO_END} if name == DEMO_MONTHS[-1] else {LATER}:
        found = month(demo, name, as_of)
        assert found["finished"] is (as_of == LATER)
        assert found["workouts"]["current"] > 0
        check_counts(demo, found)
        check_comparison(demo, found)
        check_records(demo, found)
        check_cardio(demo, found)


def test_the_months_of_the_demo_add_up_to_the_whole_log(demo: TestClient) -> None:
    found = [month(demo, name) for name in DEMO_MONTHS]
    dashboard = get(demo, "/dashboard", as_of=DEMO_END)
    assert sum(item["workouts"]["current"] for item in found) == dashboard["completed_workouts"]
    counts = {item["key"]: item["recorded"] for item in get(demo, "/data-progress")["counts"]}
    assert sum(item["recorded"]["complete"] for item in found) == counts["readiness_workouts"]
    # Each month says of the one before what that one says of itself.
    for before, after in zip(found, found[1:], strict=False):
        assert after["workouts"]["previous"] == before["workouts"]["current"]
        assert after["sets"]["previous"] == before["sets"]["current"]
        assert after["previous_recorded"] == before["recorded"]


# --- the cases --------------------------------------------------------------------------------


@pytest.fixture
def exercises(client: TestClient, run_seed: Callable[[], int]) -> dict[str, str]:
    assert run_seed() > 0
    found = get(client, "/exercises", limit=200)
    return {item["canonical_name"]: item["id"] for item in found}


def log(
    client: TestClient,
    day: str,
    entries: list[tuple[str, float | None, int]],
    *,
    equipment_id: str | None = None,
    sets: int = 3,
    rir: float | None = None,
) -> dict:
    """A completed workout: an exercise ID, a load (none is body weight) and repetitions."""
    return send(
        client,
        "POST",
        "/workouts",
        {
            "title": "Synthetic",
            "performed_on": day,
            "status": "completed",
            "exercises": [
                {
                    "exercise_id": exercise,
                    "equipment_id": equipment_id,
                    "loading_convention": "bodyweight" if load is None else "total",
                    "execution": "bilateral",
                    "sets": [
                        {
                            "set_type": "working",
                            "status": "completed",
                            "weight_kg": load,
                            "repetitions": reps,
                            "rir": rir,
                        }
                    ]
                    * sets,
                }
                for exercise, load, reps in entries
            ],
        },
        201,
    )


def test_an_empty_log_and_an_empty_month(client: TestClient, exercises: dict[str, str]) -> None:
    found = month(client)
    # Without a choice the last finished month, here across the turn of the year.
    assert (found["month"], found["latest_month"], found["first_month"]) == (
        "2026-12",
        "2027-01",
        None,
    )
    assert found["workouts"] == {"previous": 0, "current": 0, "difference": None}
    assert (found["muscles"], found["records"], found["cardio"], found["plan"]) == (
        [],
        [],
        [],
        None,
    )

    log(client, "2026-11-10", [(exercises[BENCH], 60, 8)])
    found = month(client, "2026-12")
    # Nothing on one side: the numbers stand there without a change.
    assert found["workouts"] == {"previous": 1, "current": 0, "difference": None}
    assert found["comparable"] is False
    assert found["estimates"]["changes"] == []
    assert found["first_month"] == "2026-11"
    assert month(client, "2026-11")["comparable"] is False


def test_a_month_with_only_cardio(client: TestClient) -> None:
    send(
        client,
        "POST",
        "/cardio",
        {"performed_on": "2026-12-03", "kind": "run", "distance_m": 5000},
        201,
    )
    found = month(client, "2026-12")
    assert (
        found["workouts"]["current"] == found["weeks"]["current"] == found["sets"]["current"] == 0
    )
    [run] = found["cardio"]
    assert (run["kind"], run["previous"]["entries"]) == ("run", 0)
    assert run["current"] == {
        "entries": 1,
        "duration_s": 0,
        "distance_m": 5000,
        "without_duration": 1,
        "without_distance": 0,
    }
    assert (found["first_month"], found["log_starts_on"]) == ("2026-12", None)


def test_one_workout_is_no_record_and_starts_the_log(
    client: TestClient, exercises: dict[str, str]
) -> None:
    log(client, "2026-12-15", [(exercises[BENCH], 60, 8)], rir=2)
    found = month(client, "2026-12")
    assert (found["workouts"]["current"], found["weeks"]["current"]) == (1, 1)
    assert (found["records"], found["log_starts_on"]) == ([], "2026-12-15")
    assert found["estimates"]["few_sessions"] == 1
    assert (found["recorded"]["with_rir"], found["recorded"]["working_sets"]) == (3, 3)


def test_a_log_from_the_first_day_leaves_no_month_short(
    client: TestClient, exercises: dict[str, str]
) -> None:
    log(client, "2026-11-01", [(exercises[BENCH], 60, 8)])
    assert month(client, "2026-11")["log_starts_on"] is None
    assert month(client, "2026-12")["log_starts_on"] is None


def test_the_turn_of_the_year(client: TestClient, exercises: dict[str, str]) -> None:
    bench = exercises[BENCH]
    log(client, "2026-12-30", [(bench, 60, 8)])
    log(client, "2026-12-31", [(bench, 62.5, 8)])
    log(client, "2027-01-02", [(bench, 65, 8)])
    december, january = (
        month(client, "2026-12", "2027-02-01"),
        month(client, "2027-01", "2027-02-01"),
    )
    assert (december["workouts"]["current"], december["weeks"]["current"]) == (2, 1)
    assert january["workouts"] == {
        "previous": 2,
        "current": 1,
        "difference": {"value": -1, "status": "ok"},
    }
    # The same calendar week has a workout in both months.
    assert (january["weeks"]["previous"], january["weeks"]["current"]) == (1, 1)
    [record] = [item for item in january["records"][0]["records"] if item["metric"] == "weight"]
    assert (record["value"], record["previous"]["value"]) == (65, 62.5)
    assert record["previous"]["performed_on"] == "2026-12-31"


def test_a_later_record_leaves_the_month_and_a_workout_entered_later_changes_it(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench = exercises[BENCH]

    def heaviest(name: str) -> list[tuple]:
        return [
            (item["value"], item["previous"]["value"])
            for group in month(client, name)["records"]
            for item in group["records"]
            if item["metric"] == "weight"
        ]

    log(client, "2026-10-05", [(bench, 60, 8)])
    log(client, "2026-11-05", [(bench, 65, 8)])
    assert heaviest("2026-11") == [(65, 60)]
    log(client, "2026-12-05", [(bench, 70, 8)])
    assert (heaviest("2026-11"), heaviest("2026-12")) == ([(65, 60)], [(70, 65)])
    # Found in the notebook afterwards: the record of November was none.
    log(client, "2026-10-20", [(bench, 67.5, 8)])
    assert (heaviest("2026-11"), heaviest("2026-12")) == ([], [(70, 67.5)])
    assert month(client, "2026-11")["workouts"]["previous"] == 2


def test_two_workouts_of_one_day_are_two(client: TestClient, exercises: dict[str, str]) -> None:
    log(client, "2026-12-07", [(exercises[BENCH], 60, 8)])
    log(client, "2026-12-07", [(exercises[SQUAT], 80, 8)])
    found = month(client, "2026-12")
    assert (found["workouts"]["current"], found["weeks"]["current"]) == (2, 1)
    assert found["sets"]["current"] == 6


def test_two_comparison_groups_of_an_exercise_stay_apart(
    client: TestClient, exercises: dict[str, str], equipment_payload: dict
) -> None:
    bench = exercises[BENCH]
    bar = send(client, "POST", "/equipment", equipment_payload, 201)["id"]
    for day, load in (("2026-11-03", 60), ("2026-12-03", 62.5)):
        log(client, day, [(bench, load, 8)])
        log(client, day, [(bench, load + 20, 8)], equipment_id=bar)
    found = month(client, "2026-12")
    heaviest = {
        item["group"]["equipment_id"]: record["value"]
        for item in found["records"]
        for record in item["records"]
        if record["metric"] == "weight"
    }
    assert heaviest == {None: 62.5, bar: 82.5}
    assert {item["group"]["exercise_name"] for item in found["records"]} == {BENCH}


def steady(client: TestClient, exercise: str, loads: dict[str, float]) -> None:
    for day, load in loads.items():
        log(client, day, [(exercise, load, 8)])


def test_a_change_within_the_usual_spread_is_only_counted(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench, squat = exercises[BENCH], exercises[SQUAT]
    days = ["2026-11-02", "2026-11-09", "2026-11-16", "2026-12-07", "2026-12-14", "2026-12-21"]
    # Bench press swings by 4% between two days and its best rises by 2.5%.
    steady(client, bench, dict(zip(days, (100, 96, 100, 98.5, 102.5, 98.5), strict=True)))
    # Squat goes down by 10% after days that are all alike: a number, and no word about it.
    steady(client, squat, dict(zip(days, (100, 100, 100, 90, 90, 90), strict=True)))
    found = month(client, "2026-12")["estimates"]
    [change] = found["changes"]
    assert change["group"]["exercise_name"] == SQUAT
    assert (change["change_pct"], change["spread_pct"]) == (-10, 2)
    assert (change["previous_sessions"], change["current_sessions"]) == (3, 3)
    assert (found["within_spread"], found["spread_unknown"], found["few_sessions"]) == (1, 0, 0)
    # The month that is not over has no changes at all.
    now = month(client, "2026-12", "2026-12-22")
    assert (now["estimates"], now["workouts"]["difference"]) == (None, None)
    assert now["previous"]["end"] == "2026-11-22"


def test_a_change_that_comes_only_from_body_mass_is_not_listed(
    client: TestClient, exercises: dict[str, str]
) -> None:
    for day, mass in (("2026-11-01", 80), ("2026-12-01", 90)):
        send(client, "POST", "/body-measurements", {"measured_on": day, "body_mass_kg": mass}, 201)
    for day in ("2026-11-02", "2026-11-09", "2026-12-07", "2026-12-14"):
        log(client, day, [(exercises[PULL_UP], None, 8)])
    found = month(client, "2026-12")
    assert (found["estimates"]["changes"], found["estimates"]["body_mass_only"]) == ([], 1)
    assert found["records"] == []


def test_too_few_training_days_have_no_known_spread(
    client: TestClient, exercises: dict[str, str]
) -> None:
    # Two dates in all, each with the two sessions that a comparison needs.
    for day, load in (("2026-11-09", 60), ("2026-12-09", 80)):
        log(client, day, [(exercises[BENCH], load, 8)])
        log(client, day, [(exercises[BENCH], load, 8)])
    found = month(client, "2026-12")["estimates"]
    assert (found["changes"], found["spread_unknown"]) == ([], 1)


def made_on(settings: Settings, plan: str, moment: datetime) -> None:
    """Move the day on which a plan was made. The API always takes the present one."""
    engine = make_engine(settings)
    try:
        with Session(engine) as session, session.begin():
            session.get_one(TrainingPlan, plan).created_at = moment
    finally:
        engine.dispose()


def test_modules_and_lighter_weeks_agree_with_their_pages(
    client: TestClient, exercises: dict[str, str], settings: Settings
) -> None:
    bench, row, squat, curl = (exercises[name] for name in (BENCH, ROW, SQUAT, CURL))
    plan = {
        "name": "Synthetic plan",
        "activate": True,
        "order": ["A", "B"],
        "modules": [
            {"label": "A", "name": "Press", "items": [line(bench, 3), line(row, 3)]},
            {"label": "B", "items": [line(squat, 3), line(exercises[PULL_UP], 3)]},
        ],
    }
    saved = send(client, "POST", "/plans", plan)
    made_on(settings, saved["id"], datetime(2026, 11, 15, 12, tzinfo=UTC))
    assert month(client, "2026-12")["plan"] is None
    log(client, "2026-11-20", [(bench, 60, 8), (row, 50, 8)])
    log(client, "2026-12-02", [(bench, 60, 8), (row, 50, 8)])
    log(client, "2026-12-04", [(squat, 80, 8), (exercises[PULL_UP], None, 8)])
    log(client, "2026-12-09", [(bench, 60, 8), (row, 50, 8)])
    log(client, "2026-12-11", [(curl, 10, 8)])
    found = month(client, "2026-12")["plan"]
    assert found == {
        "plan_name": "Synthetic plan",
        "created_on": "2026-11-15",
        "modules": [
            {"label": "A", "name": "Press", "previous": 1, "current": 2},
            {"label": "B", "name": None, "previous": 0, "current": 1},
        ],
        "outside": 1,
        "unclear": 0,
    }
    page = get(client, f"/plans/{saved['id']}/workouts")
    december = [item for item in page if item["performed_on"].startswith("2026-12")]
    assert len([item for item in december if item["verdict"] == "counted"]) == 3

    # The month in which the plan was made has nothing beside it, and an earlier one no plan.
    found = month(client, "2026-11")["plan"]
    assert found["modules"] == [{"label": "A", "name": "Press", "previous": None, "current": 1}]
    log(client, "2026-10-20", [(bench, 60, 8), (row, 50, 8)])
    assert month(client, "2026-10")["plan"] is None
    # The day is the one of this computer: late on 30 November here can be December in UTC.
    late = datetime(2026, 11, 30, 23, 30).astimezone(UTC)
    made_on(settings, saved["id"], late)
    assert month(client, "2026-11")["plan"]["created_on"] == "2026-11-30"

    # A week over the end of a month belongs to both.
    week = send(client, "POST", "/lighter-weeks", {"starts_on": "2026-11-28"}, 201)
    assert week
    found = month(client, "2026-12")
    [listed] = get(client, "/lighter-weeks")["weeks"]
    for name in ("lighter_weeks", "previous_lighter_weeks"):
        [item] = found[name]
        assert (item["starts_on"], item["ends_on"]) == (listed["starts_on"], listed["ends_on"])
        assert item["workouts"] == listed["workouts"] == 2
    assert month(client, "2026-10")["lighter_weeks"] == []


def test_a_draft_and_a_later_workout_do_not_count(
    client: TestClient, exercises: dict[str, str]
) -> None:
    log(client, "2026-12-05", [(exercises[BENCH], 60, 8)])
    log(client, "2026-12-20", [(exercises[BENCH], 60, 8)])
    draft = {"title": "Synthetic", "performed_on": "2026-12-06", "status": "draft", "exercises": []}
    send(client, "POST", "/workouts", draft, 201)
    assert month(client, "2026-12", "2026-12-10")["workouts"]["current"] == 1
    assert month(client, "2026-12")["workouts"]["current"] == 2


def test_the_page_says_no_judgement() -> None:
    """The words of the page, without the ones that say what is not shown."""
    text = Path(__file__).parents[1] / "frontend" / "src" / "messages.ts"
    block = (
        text.read_text(encoding="utf-8").split("\n  month: {\n")[1].split("\n  },\n  train: {")[0]
    )
    assert "Month summary" in block
    assert NEVER_SAID.findall(block) == []


def test_the_first_days_of_a_month_can_be_shown(
    client: TestClient, exercises: dict[str, str]
) -> None:
    log(client, "2027-01-01", [(exercises[BENCH], 60, 8)])
    found = month(client, "2027-01", "2027-01-01")
    assert (found["finished"], found["workouts"]["current"]) == (False, 1)
    assert found["previous"] == {"start": "2026-12-01", "end": "2026-12-01", "days": 1}
    assert found["current"]["days"] == 1
