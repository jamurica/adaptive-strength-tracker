"""The OpenPowerlifting study on an artificial sample: who enters, no look ahead, the arithmetic.

It needs the libraries of the dependency group "research" and is skipped without them. Every name
and every result here is invented.
"""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pl = pytest.importorskip("polars")
pytest.importorskip("scipy")
pytest.importorskip("sklearn")
pytest.importorskip("matplotlib")

RESEARCH = Path(__file__).resolve().parents[1] / "research"
sys.path.insert(0, str(RESEARCH))

import opl_data as data  # noqa: E402
import opl_measures as measures  # noqa: E402
import opl_models as models  # noqa: E402
import opl_origins as origins  # noqa: E402
import opl_pace as pace  # noqa: E402
import opl_study as study  # noqa: E402

FIRST = date(2014, 1, 1)


def entry(name: str, day: date, total: float, **changes) -> dict:
    """One line of the file. The three lifts are a fixed share of the total."""
    row = {
        "Name": name,
        "Sex": "M",
        "Event": "SBD",
        "Equipment": "Raw",
        "Age": float(day.year - 1990),
        "BodyweightKg": 80.0,
        **dict.fromkeys(data.ATTEMPTS),
        "Best3SquatKg": 0.36 * total,
        "Best3BenchKg": 0.24 * total,
        "Best3DeadliftKg": 0.40 * total,
        "TotalKg": total,
        "Place": "1",
        "Dots": 0.7 * total,
        "Tested": "Yes",
        "Date": day.isoformat(),
        "MeetCountry": "Nowhere",
        "Sanctioned": "Yes",
    }
    return row | changes


def cleaned(rows: list[dict], folder: Path, **options):
    csv = folder / "invented.csv"
    pl.DataFrame(rows, schema=data.COLUMNS).write_csv(csv)
    read = data.read_rows(csv)
    return data.cohort(read, data.people(read), **options)


def table_of(series: dict[int, list[tuple[int, float]]], **columns) -> origins.Table:
    """A table from ``{person: [(day, total), ...]}``."""
    rows = [
        {
            "person": person,
            "t": day,
            "tenth": 9,
            "fifth": person % 5,
            "numbered": False,
            "age": 30.0,
            "failed_t": None,
            "female": bool(person % 2),
            "total": total,
            "squat": 0.36 * total,
            "bench": 0.24 * total,
            "deadlift": 0.40 * total,
            "dots": 0.7 * total,
            "weight": 80.0,
            "experience": (day - results[0][0]) / data.YEAR,
            "tested": True,
            "made": 8,
        }
        | {name: values[person] for name, values in columns.items()}
        for person, results in series.items()
        for day, total in results
    ]
    return origins.Table.of(pl.DataFrame(rows, schema_overrides={"failed_t": pl.Int32}))


def invented(people: int = 400, seed: int = 3, pace_sd: float = 0.04, noise: float = 0.02):
    """Artificial lifters with a personal pace, noise and a meet every two to eleven months."""
    rng = np.random.default_rng(seed)
    series = {}
    for person in range(people):
        days = 16000 + np.cumsum(rng.integers(70, 330, 9))
        years = (days - days[0]) / data.YEAR
        own = 0.05 + pace_sd * rng.standard_normal()
        level = 6.2 + 0.1 * rng.standard_normal()
        values = np.exp(level + own * years + noise * rng.standard_normal(9))
        series[person] = list(zip(days.tolist(), values.tolist(), strict=True))
    return table_of(series)


@pytest.fixture(scope="module")
def table():
    return invented()


@pytest.fixture(scope="module")
def pairs(table):
    return models.make_pairs(table, models.Choice(), 0, 10**6)


# --- who enters ------------------------------------------------------------------------------


def test_every_step_of_the_cohort_removes_what_it_says(tmp_path) -> None:
    day = date(2019, 5, 4)
    rows = [
        entry("Ann Example", day, 300, Sex="F"),
        entry("Ann Example", day, 310, Sex="F"),  # another division of the same meet
        entry("Mx Example", day, 300, Sex="Mx"),
        entry("Suit Example", day, 300, Equipment="Single-ply"),
        entry("Bench Example", day, 100, Event="B"),
        entry("Friendly Example", day, 300, Sanctioned="No"),
        entry("Early Example", date(2011, 12, 31), 300),
        entry("Failed Example", day, 300, Place="DQ", TotalKg=None),
        entry("Doped Example", day, 300, Place="DD"),
        entry("Ageless Example", day, 300, Age=None),
        entry("Child Example", day, 100, Age=12.0),
        entry("Shared Example", day, 300, Age=20.0),
        entry("Shared Example", day + timedelta(days=200), 500, Age=45.0),
        entry("Two Places", day, 300),
        entry("Two Places", day, 200, MeetCountry="Elsewhere"),
        entry("Both Example", day, 300),
        entry("Both Example", day + timedelta(days=90), 300, Sex="F"),
    ]
    results, steps = cleaned(rows, tmp_path)
    assert [step.people for step in steps] == [13, 12, 9, 8, 6, 6, 5, 2, 1]
    assert results["total"].to_list() == [310]
    assert "Name" not in results.columns  # nothing behind this point knows a name
    kept, _ = cleaned(rows, tmp_path, conflicts=True)
    assert kept["person"].n_unique() == 4


def test_a_disqualification_after_a_result_is_known_and_an_earlier_one_is_not(tmp_path) -> None:
    day = date(2019, 5, 4)
    rows = [
        entry("Ann Example", day - timedelta(days=30), 1, Place="DQ", TotalKg=None),
        entry("Ann Example", day, 300),
        entry("Ann Example", day + timedelta(days=60), 1, Place="DQ", TotalKg=None),
        entry("Ann Example", day + timedelta(days=90), 310),
    ]
    results, _ = cleaned(rows, tmp_path)
    failed = (day + timedelta(days=60) - date(1970, 1, 1)).days
    assert results["failed_t"].to_list() == [failed, None]


def test_the_age_at_a_meet_comes_from_this_meet_and_earlier_ones(tmp_path) -> None:
    day = date(2019, 5, 4)
    rows = [
        entry("Ann Example", day, 300, Age=None),
        entry("Ann Example", day + timedelta(days=200), 300, Age=30.0),
        entry("Ann Example", day + timedelta(days=565), 300, Age=None),
    ]
    results, _ = cleaned(rows, tmp_path)
    ages = results["age"].to_list()
    assert ages[0] is None
    assert ages[1] == pytest.approx(30.5) and ages[2] == pytest.approx(31.5, abs=0.01)


def test_the_parts_share_no_person_and_the_working_part_ends_at_the_cutoff(tmp_path) -> None:
    rows = [
        entry(f"Lifter {number}", date(2022, 12, 31) + timedelta(days=step), 300)
        for number in range(60)
        for step in (0, 1)
    ]
    results, _ = cleaned(rows, tmp_path)
    work, test = data.split(results)
    assert not set(work["person"]) & set(test["person"])
    assert work["t"].max() < data.day(data.CUTOFF) <= test["t"].max()
    assert set(test["tenth"]) <= {0, 1, 2} and set(work["tenth"]) <= set(range(3, 10))


def test_people_with_the_same_name_and_another_number_stay_on_one_side() -> None:
    assert (
        data.tenth("Ann Example") == data.tenth("Ann Example #1") == data.tenth("ann example #27")
    )
    assert data.fifth("Ann Example") == data.fifth("Ann Example #2")
    shares = np.bincount([data.tenth(f"Lifter {number}") for number in range(20_000)]) / 20_000
    assert shares == pytest.approx(0.1, abs=0.01)


# --- origins and targets ---------------------------------------------------------------------


def test_an_origin_needs_three_results_over_half_a_year_in_two_years() -> None:
    table = table_of(
        {
            0: [(16000, 300), (16100, 310), (16179, 320), (16180, 330)],
            1: [(16000, 300), (16400, 310), (16731, 320)],
        }
    )
    found = origins.history(table)
    assert origins.eligible(found).tolist() == [False, False, False, True, False, False, False]
    assert found.count.tolist() == [1, 2, 3, 4, 1, 2, 2]


def test_the_target_is_the_next_result_in_the_window_of_its_horizon() -> None:
    days = [0, 100, 200, 260, 382, 626, 1114]  # gaps of 60, 122, 244 and 488 from the third on
    table = table_of({0: [(16000 + day, 300 + day / 10) for day in days]})
    found = models.make_pairs(table, models.Choice(), 0, 10**6)
    assert found.origin.tolist() == [3, 4] and found.horizon.tolist() == [6, 12]
    first = models.make_pairs(table, models.Choice(target="window"), 0, 10**6)
    chosen = set(zip(first.origin.tolist(), first.target.tolist(), first.horizon.tolist()))
    assert (2, 4, 6) in chosen and (2, 5, 12) in chosen


def test_nothing_after_the_origin_changes_a_forecast(table, pairs) -> None:
    fitted = models.Fitted.fit(pairs, models.Trees(rounds=20), 1)
    rows = np.flatnonzero(pairs.origin - table.start[pairs.origin] == 4)
    before = fitted.forecast(pairs.take(rows))
    place = np.arange(len(table)) - table.start
    changed = {
        name: np.where(place > 4, values * 3, values)
        if name in ("total", "dots", "weight")
        else values
        for name, values in table.columns.items()
    }
    other = origins.Table(table.person, table.t, table.start, changed)
    again = models.make_pairs(other, models.Choice(), 0, 10**6)
    after = fitted.forecast(again.take(np.flatnonzero(np.isin(again.origin, pairs.origin[rows]))))
    for name in models.MODELS:
        assert after[name] == pytest.approx(before[name]), name


# --- the forecasts ---------------------------------------------------------------------------


def test_the_last_pace_is_the_least_squares_line(pairs) -> None:
    found = models.simple(pairs)["last_pace"]
    for row in (0, 57, len(found) - 1):
        n = pairs.line["n"][row]
        slope, now = np.polyfit(pairs.x[row, :n], pairs.y[row, :n], 1)
        assert found[row] == pytest.approx(now + slope * pairs.delta[row])
        rest = pairs.y[row, :n] - now - slope * pairs.x[row, :n]
        spread = ((pairs.x[row, :n] - pairs.x[row, :n].mean()) ** 2).sum()
        assert pairs.line["error"][row] == pytest.approx(
            np.sqrt((rest**2).sum() / max(n - 2, 1) / spread)
        )


def test_the_blend_is_the_expected_value_of_its_model(pairs) -> None:
    """Against the plain formula with a level that is almost unknown."""
    blend = models.Blend(noise=0.0004, wander=0.0009, pace=0.002)
    mean = np.full(len(pairs.origin), 0.05)
    found = blend.change(pairs, mean)
    for row in (0, 99, len(found) - 1):
        n = pairs.line["n"][row]
        times = np.r_[pairs.x[row, :n], pairs.delta[row]] - pairs.x[row, n - 1]
        cover = 1e4 + blend.wander * np.minimum.outer(times, times)
        cover = cover + blend.pace * np.outer(times, times) + blend.noise * np.eye(n + 1)
        centred = pairs.y[row, :n] - 6 - 0.05 * times[:n]
        ahead = 6 + 0.05 * times[n] + cover[n, :n] @ np.linalg.solve(cover[:n, :n], centred)
        assert pairs.y[row, 0] + found[row] == pytest.approx(ahead, abs=1e-5)


def test_the_blend_finds_the_noise_and_the_paces_that_were_put_in() -> None:
    pairs = models.make_pairs(invented(people=1500), models.Choice(), 0, 10**6)
    mean = models.MeanPace.fit(pairs).pace(pairs)
    assert mean.mean() == pytest.approx(0.05, abs=0.01)
    blend = models.Blend.fit(pairs, mean, 1)
    assert blend.noise**0.5 == pytest.approx(0.02, abs=0.003)
    assert blend.pace**0.5 == pytest.approx(0.04, abs=0.012)
    assert blend.wander**0.5 < 0.015


def test_where_the_pace_is_real_the_blend_wins_and_where_it_is_not_the_last_pace_loses() -> None:
    steady = models.make_pairs(invented(pace_sd=0.15, noise=0.01), models.Choice(), 0, 10**6)
    noisy = models.make_pairs(invented(pace_sd=0.0, noise=0.05), models.Choice(), 0, 10**6)
    skills = {}
    for name, found in (("steady", steady), ("noisy", noisy)):
        judged = measures.judge(found, models.crossed(found, models.Trees(rounds=50), 1))
        skills[name] = {model: values["skill"] for model, values in judged["6"]["models"].items()}
    assert min(skills["steady"]["blend"], skills["steady"]["last_pace"]) > 0.5
    assert skills["noisy"]["last_pace"] < 0 < 0.1 < skills["noisy"]["blend"]


# --- measures --------------------------------------------------------------------------------


def test_every_person_has_the_same_weight(pairs) -> None:
    for horizon in origins.HORIZONS:
        here = pairs.horizon == horizon
        sums = measures.by_person(pairs.person[here], pairs.weight[here])
        assert sums == pytest.approx(1)


@pytest.mark.parametrize(
    ("skill", "low", "high", "more", "expected"),
    [
        (0.10, 0.02, 0.18, 0.0, "better"),
        (0.10, 0.02, 0.18, 2.1, "better, but too high too often"),
        (0.09, 0.02, 0.18, 0.0, "real but small"),
        (0.30, -0.01, 0.60, 0.0, "no difference"),
        (-0.30, -0.60, -0.01, 0.0, "worse"),
    ],
)
def test_the_limit_of_the_protocol(skill, low, high, more, expected) -> None:
    assert measures.label(skill, low, high, more) == expected


def test_the_measures_are_those_of_the_plain_formulas(pairs) -> None:
    forecasts = models.simple(pairs)
    judged = measures.judge(pairs, forecasts, measures.spreads(pairs, forecasts), samples=50)
    here = pairs.horizon == 6
    error = 100 * (np.exp(forecasts["last_pace"][here] - pairs.actual[here]) - 1)
    person = pairs.person[here]
    each = [np.abs(error[person == one]).mean() for one in np.unique(person)]
    found = judged["6"]["models"]["last_pace"]
    assert found["error"] == pytest.approx(np.mean(each))
    high = [np.mean(error[person == one] > 5) for one in np.unique(person)]
    assert found["too_high"] == pytest.approx(100 * np.mean(high))
    assert found["covered"] == pytest.approx(80, abs=1)  # in the sample that made the interval


def test_the_bootstrap_draws_people() -> None:
    """Ten copies of each result of a person add nothing to the certainty."""
    rng = np.random.default_rng(1)
    person, value = np.arange(300), rng.standard_normal(300)
    _, once = measures.ratios(person, value, np.ones(300))
    _, tenfold = measures.ratios(np.repeat(person, 10), np.repeat(value, 10), np.ones(3000))
    assert np.std(tenfold) == pytest.approx(np.std(once))
    assert np.std(once) == pytest.approx(value.std() / 300**0.5, rel=0.1)


# --- questions 1 and 3, checks ---------------------------------------------------------------


def test_the_pace_is_found_within_the_person_and_not_between_people() -> None:
    """Strong people with little experience, weak ones with much: the own pace is still +5%."""
    rng = np.random.default_rng(5)
    series, experience = {}, {}
    for person in range(300):
        begun = float(rng.uniform(0, 8))
        days = 16000 + np.cumsum(rng.integers(90, 300, 5))
        years = (days - days[0]) / data.YEAR
        totals = np.exp(6.5 - 0.1 * begun + 0.05 * years + 0.01 * rng.standard_normal(5))
        series[person] = list(zip(days.tolist(), totals.tolist(), strict=True))
        experience[person] = begun
    table = table_of(series, experience=experience)
    found = pace.question_1(table, 0, 10**6)
    assert found["overall"]["total"]["pace"] == pytest.approx(5.1, abs=0.3)
    for band in found["alone"]["experience"] + found["together"]["experience"]:
        assert band["pace"] == pytest.approx(5.1, abs=0.8)
    assert found["overall"]["weight"]["pace"] == pytest.approx(0)


def test_a_level_from_the_same_result_shows_a_change_that_is_only_luck() -> None:
    found = pace.question_1(invented(people=800, pace_sd=0, noise=0.05), 0, 10**6)["alone"]
    wrong = [band["pace"] for band in found["level_wrong"]]
    right = [band["pace"] for band in found["level"]]
    assert wrong[0] - wrong[2] > 5
    assert abs(right[0] - right[2]) < 3


def test_the_own_gate_reads_only_earlier_forecasts(table) -> None:
    gate = study.own_gate(table, models.Choice())
    every = models.make_pairs(table, models.Choice(), 0, 10**6)
    known = models.simple(every)
    errors = {
        name: np.abs(models.percent(known[name], every.actual))
        for name in ("last_pace", "no_change", "median_3")
    }
    for row in range(0, len(table), 37):
        past = (every.person == table.person[row]) & (table.t[every.target] <= table.t[row])
        if past.sum() < 3:
            expected = -1
        else:
            own = errors["last_pace"][past].sum()
            expected = int(
                own <= 0.9 * errors["no_change"][past].sum()
                and own <= 0.9 * errors["median_3"][past].sum()
            )
        assert gate[row] == expected


def test_the_check_for_leaks_finds_no_changed_history(monkeypatch, table) -> None:
    monkeypatch.setattr(study, "WORK", (0, 10**6))
    assert study.cut_histories(table, people=100) == 0


def test_the_test_part_opens_only_with_committed_code(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(study, "OPENINGS", tmp_path / "openings.jsonl")
    monkeypatch.setattr(study, "git", lambda *words: " M research/opl_models.py")
    with pytest.raises(SystemExit):
        study.open_test("first")
    assert not study.OPENINGS.exists()
    monkeypatch.setattr(study, "git", lambda *words: "" if words[0] == "status" else "abc1234")
    assert study.open_test("first")["opening"] == 1
    assert study.open_test("repetition")["opening"] == 2


def test_a_share_of_the_last_pace_is_told_from_a_gain_that_everybody_has() -> None:
    """Without personal paces the share is needed only while the constant gain is left out."""
    for pace_sd, noise, real in ((0.0, 0.03, False), (0.15, 0.01, True)):
        found = models.make_pairs(
            invented(people=800, pace_sd=pace_sd, noise=noise), models.Choice(), 0, 10**6
        )
        plain = study.plain_gains(found, found)
        share = plain["both"]["share_of_the_last_pace"]
        assert plain["share"]["share_of_the_last_pace"] > 0.4  # alone it looks real in both
        assert share > 0.5 if real else share < 0


def test_numbers_without_a_meaning_become_null() -> None:
    values = {"a": float("inf"), "b": [float("nan"), np.float64(-1e57)], "c": np.float64(1.23456)}
    assert study.rounded(values) == {"a": None, "b": [None, None], "c": 1.2346}


# --- what is published -----------------------------------------------------------------------


def test_the_published_numbers_are_aggregates_of_at_least_50_people() -> None:
    if not study.RESULTS.exists():
        pytest.skip("not computed yet")
    counts = []

    def read(value, key="") -> None:
        if isinstance(value, dict):
            for name, item in value.items():
                read(item, name)
        elif isinstance(value, list):
            for item in value:
                read(item, key)
        elif key == "people":
            counts.append(value)

    def refuse(text: str):
        raise AssertionError(f"{text} is not JSON")

    text = study.RESULTS.read_text(encoding="utf-8")
    read(json.loads(text, parse_constant=refuse))
    assert counts and min(counts) >= measures.SMALLEST_CELL
