"""The V0.4 forecast replay: no look-ahead, the models, the gate, stagnation and private data."""

import importlib.util
import random
import sys
from dataclasses import fields, replace
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from types import ModuleType

import pytest
from ast_app.analytics import (
    BodyMassMeasurement,
    BodyMassSeries,
    SetObservation,
    session_bests,
)
from ast_app.config import ROOT_DIR, Settings
from ast_app.domain import LoadingConvention
from ast_app.forecasting import ForecastConfig, StagnationState, build_histories
from fastapi.testclient import TestClient
from test_progression import START, group, session

API = "/api/v1"
MANIFEST = {"input": "Synthetic test history", "base commit (HEAD)": "test"}
ADDED = group(LoadingConvention.ADDED, exercise="exercise-b")


@pytest.fixture(scope="module")
def fr() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "forecast_replay", ROOT_DIR / "research" / "forecast_replay.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["forecast_replay"] = module
    spec.loader.exec_module(module)
    return module


def history(rng: random.Random, *, weeks: int = 30) -> tuple[list[SetObservation], BodyMassSeries]:
    """Two synthetic groups with irregular sessions, rising loads, 5–14 reps and body mass."""
    observations: list[SetObservation] = []
    day = START
    load = 80.0
    for index in range(weeks):
        day += timedelta(days=rng.choice((3, 4, 7, 7, 7, 10, 14)))
        load += rng.uniform(-2.5, 3.5)
        reps = [rng.randint(5, 14) for _ in range(3)]
        observations += session(day, f"{load:.1f}", reps)
        observations += session(
            day, f"{load / 4:.1f}", [rng.randint(4, 12)], key=ADDED, workout=f"b-{index}"
        )
    measurements = [
        BodyMassMeasurement(START + timedelta(days=7 * week), Decimal(f"{80 + week / 10:.1f}"))
        for week in range(weeks * 2)
    ]
    return observations, BodyMassSeries(measurements, max_age_days=30)


def line(fr: ModuleType, day: date, values: list[float], *, step: int = 7) -> list:
    """DatePoints of a normal-confidence series at 8 repetitions, one every ``step`` days."""
    return [
        fr.DatePoints(
            day + timedelta(days=step * i),
            fr.Point(day + timedelta(days=step * i), value, 8, fr.NORMAL),
            None,
        )
        for i, value in enumerate(values)
    ]


def by_origin(forecasts: list) -> dict:
    return {(item.key, item.variant, item.horizon, item.origin): item for item in forecasts}


@pytest.mark.parametrize("seed", range(25))
def test_nothing_after_an_origin_changes_its_forecasts(fr: ModuleType, seed: int) -> None:
    """Changing values after the origin, appending sessions or later body mass changes nothing."""
    rng = random.Random(seed)
    observations, body_mass = history(rng)
    dates = sorted({item.performed_on for item in observations})
    cutoff = dates[rng.randint(8, len(dates) - 6)]
    points = fr.session_points(observations, body_mass=body_mass)

    def other_reps(count: int) -> int:
        # Another count in the same confidence class, so every date stays in the same series.
        return rng.randint(1, 10) if count <= 10 else rng.randint(11, 15)

    # The same dates after the cutoff with other loads and repetitions, sessions after the end,
    # and body mass measured after the cutoff 25 kg heavier.
    edited = [
        replace(
            item,
            weight_kg=item.weight_kg * Decimal("1.3") if item.weight_kg else None,
            repetitions=other_reps(item.repetitions),
        )
        if item.performed_on > cutoff
        else item
        for item in observations
    ]
    last = dates[-1]
    edited += session(last + timedelta(days=5), "500", [3, 3]) + session(
        last + timedelta(days=9), "1", [15], key=ADDED, workout="b-extra"
    )
    heavier = BodyMassSeries(
        [
            BodyMassMeasurement(
                START + timedelta(days=7 * week),
                Decimal(f"{80 + week / 10:.1f}")
                + (Decimal(25) if START + timedelta(days=7 * week) > cutoff else 0),
            )
            for week in range(60)
        ],
        max_age_days=30,
    )
    changed = fr.session_points(edited, body_mass=heavier)

    for key in points:
        assert [d for d in points[key] if d.performed_on <= cutoff] == [
            d for d in changed[key] if d.performed_on <= cutoff
        ]
    for variant in fr.VARIANTS:
        before = by_origin(fr.replay(points, variant=variant))
        after = by_origin(fr.replay(changed, variant=variant))
        checked = 0
        for index, item in before.items():
            if item.origin > cutoff:
                continue
            # Target dates are unchanged, so every forecast made at the origin must be too.
            assert after[index].target == item.target
            assert after[index].predictions == item.predictions
            assert after[index].history_points == item.history_points
            checked += 1
        assert checked > 0


def test_a_forecast_sees_only_its_history(fr: ModuleType) -> None:
    points = line(fr, START, [100, 101, 102, 103, 104, 105])
    history = fr.series(points, fr.N10)
    model = fr.MODELS[0]
    with pytest.raises(ValueError, match="on or before its origin"):
        fr.forecast(model, history, history[-2].performed_on, history[-1].performed_on)
    with pytest.raises(ValueError, match="after its origin"):
        fr.forecast(model, history, history[-1].performed_on, history[-1].performed_on)


def test_models_on_hand_computed_series(fr: ModuleType) -> None:
    models = {model.name: model for model in fr.MODELS}
    # 100 kg rising by 1 kg a week, weekly for 10 weeks.
    history = fr.series(line(fr, START, [100 + week for week in range(10)]), fr.N10)
    origin = history[-1].performed_on
    target = origin + timedelta(days=28)
    expected_line = 109 + 4

    def at(name: str) -> float | None:
        return fr.forecast(models[name], history, origin, target)

    assert at("naive") == 109
    assert at("median_3") == 108
    assert at("mean_3") == pytest.approx(108)
    assert at("linear_56") == pytest.approx(expected_line)
    assert at("linear_84") == pytest.approx(expected_line)
    assert at("linear_84_range") == pytest.approx(expected_line)
    assert at("theil_sen_84") == pytest.approx(expected_line)
    # Holt starts with no trend and approaches the line from below.
    assert 109 < at("holt") < expected_line
    level = 100.0
    for value in range(101, 110):
        level = 0.3 * value + 0.7 * level
    assert at("ses_0.3") == pytest.approx(level)


def test_the_proposed_trend_needs_six_points_over_six_weeks(fr: ModuleType) -> None:
    proposed = next(model for model in fr.MODELS if model.name == "linear_84_range")
    # Six points in five weeks: too short a span.
    short = fr.series(line(fr, START, [100, 101, 102, 103, 104, 105]), fr.N10)
    origin = short[-1].performed_on
    assert fr.forecast(proposed, short, origin, origin + timedelta(days=14)) is None
    # Seven weekly points span six weeks.
    enough = fr.series(line(fr, START, [100, 101, 102, 103, 104, 105, 106]), fr.N10)
    origin = enough[-1].performed_on
    assert fr.forecast(proposed, enough, origin, origin + timedelta(days=14)) == pytest.approx(108)
    # Points older than 84 days do not count.
    old = fr.series(line(fr, START, [100] * 3 + [101] * 4, step=21), fr.N10)
    origin = old[-1].performed_on
    assert fr.forecast(proposed, old, origin, origin + timedelta(days=14)) is None


def test_a_change_of_repetitions_restarts_the_trend(fr: ModuleType) -> None:
    config, point = fr.DEFAULT_CONFIG, fr.Point
    # Ten weeks of 12-repetition sets, then four of 8: the estimate jumps at the change.
    days = [
        fr.DatePoints(
            START + timedelta(weeks=week),
            point(START + timedelta(weeks=week), 100 + week / 5, 8, fr.NORMAL)
            if week >= 10
            else None,
            point(START + timedelta(weeks=week), 106 + week / 5, 12, fr.LOW) if week < 10 else None,
        )
        for week in range(14)
    ]
    mixed = fr.series(days, fr.N15)
    assert [p.repetitions for p in fr.current_range(mixed, config)] == [8, 8, 8, 8]
    proposed = next(model for model in fr.MODELS if model.name == "linear_84_range")
    unfiltered = next(model for model in fr.MODELS if model.name == "linear_84")
    origin = mixed[-1].performed_on
    target = origin + timedelta(days=28)
    # Only four points in the new range: no trend rather than a slope across the change.
    assert fr.forecast(proposed, mixed, origin, target) is None
    # Without the filter the jump of −6 kg reads as a falling pace.
    assert fr.forecast(unfiltered, mixed, origin, target) < mixed[-1].value
    # The normal-confidence series starts at the change and has no jump at all.
    assert [p.repetitions for p in fr.series(days, fr.N10)] == [8, 8, 8, 8]
    # Alternating 10 and 12 repetitions stay within the range.
    alternating = [
        point(START + timedelta(weeks=w), 100.0, 10 if w % 2 else 12, fr.NORMAL) for w in range(8)
    ]
    assert len(fr.current_range(alternating, config)) == 8


def test_session_points_match_session_bests(fr: ModuleType) -> None:
    observations, body_mass = history(random.Random(5))
    points = fr.session_points(observations, body_mass=body_mass)
    bests = session_bests(observations, as_of=date.max, body_mass=body_mass)
    for group_sessions in bests.groups:
        per_day: dict[date, float] = {}
        for item in group_sessions.sessions:
            if item.best_raw_e1rm is not None:
                value = float(item.best_raw_e1rm.value)
                per_day[item.performed_on] = max(per_day.get(item.performed_on, value), value)
        assert {
            p.performed_on: p.value for p in fr.series(points[group_sessions.key], fr.N10)
        } == per_day
    # The n ≤ 15 series adds dates whose best set had 11–15 repetitions, never replaces one.
    for key, days in points.items():
        normal = {p.performed_on: p for p in fr.series(days, fr.N10)}
        for p in fr.series(days, fr.N15):
            if p.performed_on in normal:
                assert p == normal[p.performed_on]
            else:
                assert p.confidence == fr.LOW and 11 <= p.repetitions <= 15


def test_errors_are_relative_and_the_gate_counts_groups_and_dates(fr: ModuleType) -> None:
    # Three groups, 100 and 200 kg, the same relative movement: kg errors differ, percent do not.
    keys = [group(exercise=f"exercise-{name}") for name in "xyz"]
    values = [100, 104, 98, 103, 101, 105, 99, 104, 102, 106, 100, 105, 103, 107, 101]
    points = {
        keys[0]: line(fr, START, values),
        keys[1]: line(fr, START, [2 * v for v in values]),
        keys[2]: line(fr, START + timedelta(days=1), values),
    }
    forecasts = fr.replay(points, variant=fr.N10)
    first, second = ([f for f in forecasts if f.key == key and f.horizon == 14] for key in keys[:2])
    assert [f.error("naive") for f in first] == pytest.approx([f.error("naive") for f in second])
    sample = first[0]
    assert sample.error("naive") == pytest.approx(
        100 * (sample.predictions["naive"] - sample.observed) / sample.observed
    )
    result = fr.gate(forecasts, 14)
    shared = fr.common((f for f in forecasts if f.horizon == 14), ("naive", "linear_84_range"))
    assert result.forecasts == len(shared)
    assert result.groups == 3
    # The first two groups share their dates, the third is a day later.
    assert result.target_dates == 2 * len({f.target for f in shared if f.key == keys[0]})
    assert result.evidence == (
        result.forecasts >= 20 and result.groups_with_minimum >= 3 and result.target_dates >= 10
    )
    # Two groups are never enough, however many forecasts they give.
    two = fr.gate([f for f in forecasts if f.key != keys[2]], 14)
    assert not two.enough_groups and not two.passes


def test_a_trend_is_shown_only_up_to_the_first_failing_horizon(fr: ModuleType) -> None:
    def fake(horizon: int, passes: bool):
        return type("G", (), {"horizon": horizon, "passes": passes})()

    gates = [fake(84, True), fake(14, True), fake(28, False), fake(56, True)]
    assert fr.shown_horizons(gates) == (14,)
    assert fr.shown_horizons([fake(14, False), fake(28, True)]) == ()


def test_constant_strength_profiles(fr: ModuleType) -> None:
    epley = dict(fr.PROFILES)["Epley"]
    # Epley and Brzycki agree at 10 repetitions, so an Epley-like person at RIR 0 is estimated
    # exactly there, and the 12-repetition set reads higher.
    assert fr.raw_at_constant_strength(epley, 10, 0, fr.DEFAULT_MODEL) == pytest.approx(1)
    assert fr.raw_at_constant_strength(epley, 12, 0, fr.DEFAULT_MODEL) > 1
    assert fr.raw_at_constant_strength(epley, 16, 0, fr.DEFAULT_MODEL) is None


def test_the_report_is_deterministic(fr: ModuleType) -> None:
    observations, body_mass = history(random.Random(11))
    inputs = fr.Inputs(exercise_names={"exercise-a": "Synthetic Press"}, body_mass=body_mass)
    points = fr.session_points(observations, body_mass=body_mass)
    report = fr.render(points, inputs, MANIFEST)
    shuffled = observations[:]
    random.Random(3).shuffle(shuffled)
    again = fr.render(fr.session_points(shuffled, body_mass=body_mass), inputs, MANIFEST)
    assert again == report
    assert "| input | Synthetic test history |" in report
    assert "Synthetic Press · no device · total · bilateral" in report
    assert "## Thresholds" in report and "### n ≤ 15" in report
    assert "periodized" not in report
    assert "Naive error by training phase" not in report


def test_the_replay_uses_the_accepted_product_rules(fr: ModuleType) -> None:
    product, replayed = ForecastConfig(), fr.DEFAULT_CONFIG
    for item in fields(replayed):
        if item.name in {"version", "proposed_trend"}:
            continue
        assert getattr(replayed, item.name) == getattr(product, item.name), item.name
    assert replayed.version.startswith(f"{product.version} (accepted")


def test_the_stagnation_section_counts_the_product_states(fr: ModuleType) -> None:
    observations, body_mass = history(random.Random(11))
    inputs = fr.Inputs(exercise_names={"exercise-a": "Synthetic Press"}, body_mass=body_mass)
    points = fr.session_points(observations, body_mass=body_mass)
    histories = build_histories(observations, body_mass=body_mass)
    report = fr.render(points, inputs, MANIFEST, histories=histories)
    assert "## Stagnation" not in fr.render(points, inputs, MANIFEST)
    section = report.split("## Stagnation", 1)[1]
    assert "| State | Reason | Group-dates |" in section
    assert "deload" not in section
    for state in (StagnationState.STALLED, StagnationState.DECLINING, StagnationState.NOT_STALLED):
        assert f"| {state.value} | – |" in section
    # Reference dates step back 7 days from the last date, down to the first training date.
    dates = fr.reference_dates(date(2026, 3, 1), date(2026, 2, 14))
    assert dates == [date(2026, 2, 15), date(2026, 2, 22), date(2026, 3, 1)]


def test_a_database_is_replayed_read_only(
    fr: ModuleType,
    client: TestClient,
    settings: Settings,
    bench: dict,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for week, reps in enumerate((8, 9, 10, 8, 9, 12)):
        response = client.post(
            f"{API}/workouts",
            json={
                "title": "Synthetic forecast replay",
                "performed_on": (START + timedelta(weeks=week)).isoformat(),
                "status": "completed",
                "exercises": [
                    {
                        "exercise_id": bench["id"],
                        "loading_convention": "total",
                        "execution": "bilateral",
                        "sets": [
                            {
                                "set_type": "working",
                                "status": "completed",
                                "weight_kg": 60 + week,
                                "repetitions": reps,
                            }
                        ],
                    }
                ],
            },
        )
        assert response.status_code == 201, response.text
    database = Path(settings.database_url.removeprefix("sqlite:///"))
    before = database.read_bytes()
    monkeypatch.setenv("AST_DATABASE_URL", f"sqlite:///{(tmp_path / 'working.sqlite3').as_posix()}")
    output = fr.run(database, tmp_path / "forecast.md", user_id=fr.current_user_id())
    assert database.read_bytes() == before
    report = output.read_text(encoding="utf-8")
    assert "| input | Your database (read-only) |" in report
    assert "| Barbell Bench Press · no device · total · bilateral | 5 | 1 |" in report
    assert "## Stagnation" in report
    with pytest.raises(SystemExit, match="inside the repository"):
        fr.run(database, ROOT_DIR / "research" / "mine.md", user_id=fr.current_user_id())
    assert not (ROOT_DIR / "research" / "mine.md").exists()
