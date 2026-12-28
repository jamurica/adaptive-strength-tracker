"""Walk-forward replay of goal forecasts on session-best raw e1RM (V0.4, research only).

Nothing here is product code, and nothing is written to a database. For every comparison group the
series has one point per training date: the best raw e1RM (Epley and Brzycki ensemble, completed
repetitions without RIR) among the counted sets of that date, with the repetitions of that set.

At every origin date t a model sees only the points dated on or before t. Its forecast is compared
with the first point dated from t + h to t + h + 7 days. Errors are relative (forecast minus
observed, in percent of the observed value), so groups with different loads can be pooled
(decision D5). Two series are replayed (decision D4):

- ``n ≤ 10``: normal-confidence estimates only, the main series;
- ``n ≤ 15``: the same, and on a date without a normal-confidence estimate the best low-confidence
  one (11–15 repetitions), flagged as low confidence.

By default the script builds the synthetic demo database (``scripts/seed_demo.py``, default seed and
end date) in a temporary folder and writes ``research/forecast-replay.md``. The demo is periodized
and its loads come from Epley, so it shows the procedure, not which model is better for real
training.

The configuration is the accepted ``ast-forecast-v2`` (2026-12-23). The product holds the same values
in ``ast_app.forecasting.ForecastConfig``, and a test checks that they agree. The stagnation section
uses the product's own ``assess_stagnation``.

To replay your own database, pass ``--database``. It is opened read-only, and the report holds your
training data, so it must be written outside the repository or into the Git-ignored ``.ast-local``
folder (the default for your database is ``.ast-local/forecast-replay.md``):

    .\\.venv\\Scripts\\python.exe research\\forecast_replay.py --database .ast-local\\ast.sqlite3
"""

import argparse
import importlib.util
import math
import statistics
import sys
import tempfile
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from types import ModuleType

from ast_app.analytics import (
    DEFAULT_MODEL,
    NO_BODY_MASS,
    BodyMassSeries,
    ComparisonKey,
    Confidence,
    ModelConfig,
    SetObservation,
    set_load,
)
from ast_app.analytics.estimation import estimate_e1rm, set_strength
from ast_app.analytics.observations import group_by_key, key_order, set_exclusion
from ast_app.config import ROOT_DIR, Settings
from ast_app.forecasting import (
    DEFAULT_FORECAST_CONFIG,
    GroupHistory,
    StagnationState,
    assess_stagnation,
    build_histories,
    evaluate_gates,
    is_active,
)
from ast_app.identity import current_user_id

DEMO_REPORT = ROOT_DIR / "research" / "forecast-replay.md"
PRIVATE_REPORT = ROOT_DIR / ".ast-local" / "forecast-replay.md"
NORMAL, LOW = "normal", "low"
N10, N15 = "n ≤ 10", "n ≤ 15"
VARIANTS = (N10, N15)


def _sibling(name: str) -> ModuleType:
    """Load another research script, which keeps the shared database and output rules in one place."""
    loaded = sys.modules.get(name)
    if loaded is not None:
        return loaded
    spec = importlib.util.spec_from_file_location(name, ROOT_DIR / "research" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


progression_replay = _sibling("progression_replay")
Inputs = progression_replay.Inputs
table = progression_replay.table
check_output = progression_replay.check_output


@dataclass(frozen=True, slots=True, kw_only=True)
class ReplayConfig:
    """The accepted ``ast-forecast-v2``: fixed before any evaluation, never tuned per user.

    Proposed in checkpoint 1 and accepted by the user on 2026-12-23 (DECISIONS 059–065).
    """

    version: str = "ast-forecast-v2 (accepted 2026-12-23, with the neutral state of 2026-12-28)"
    # Days ahead. The longest forecast is min(26 weeks, span of usable history) (decision D8).
    horizons: tuple[int, ...] = (14, 28, 56, 84, 126, 182)
    target_window_days: int = 7
    # Points on or before the origin before any forecast is scored.
    min_history_points: int = 4
    # Measurability (plan section 3): points with the series in the last 12 weeks.
    measurable_points: int = 6
    measurable_days: int = 84
    # The one trend model (decision D7); see MODELS. The name is kept from the proposal.
    proposed_trend: str = "linear_84_range"
    trend_days: int = 84
    trend_points: int = 6
    # The trend's points must span at least this many days, about one training block.
    trend_span_days: int = 42
    # Current repetition range: points whose repetitions are within this many of the median of the
    # last points' repetitions.
    rep_tolerance: int = 2
    rep_reference_points: int = 3
    # Evidence gate (decision D5): pooled relative errors at one horizon.
    gate_forecasts: int = 20
    gate_groups: int = 3
    gate_group_forecasts: int = 3
    gate_target_dates: int = 10
    gate_skill: float = 0.10


DEFAULT_CONFIG = ReplayConfig()


@dataclass(frozen=True, slots=True)
class Point:
    """The best raw e1RM of one training date in one comparison group."""

    performed_on: date
    value: float
    repetitions: int
    confidence: str


@dataclass(frozen=True, slots=True)
class DatePoints:
    performed_on: date
    normal: Point | None
    low: Point | None


def session_points(
    observations: Iterable[SetObservation],
    *,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    strength: ModelConfig = DEFAULT_MODEL,
) -> dict[ComparisonKey, list[DatePoints]]:
    """Per group and training date, the best normal- and low-confidence raw e1RM.

    The counted sets, loads and estimates are those of the records and session bests: a set's
    load uses only body mass measured on or before its date. Several workouts on one date give one
    point, the best of the date. A tie keeps the first set in recorded order.
    """
    result: dict[ComparisonKey, list[DatePoints]] = {}
    for key, ordered in group_by_key(observations, start=None, end=date.max).items():
        days: dict[date, dict[str, Point]] = {}
        for observation in ordered:
            if set_exclusion(observation) is not None:
                continue
            load = set_load(observation, body_mass)
            if load.load_kg is None:
                continue
            raw = set_strength(observation, load, strength).raw
            if raw is None:
                continue
            level = NORMAL if raw.confidence == Confidence.NORMAL else LOW
            point = Point(
                observation.performed_on, float(raw.ensemble_kg), observation.repetitions, level
            )
            best = days.setdefault(observation.performed_on, {})
            if level not in best or point.value > best[level].value:
                best[level] = point
        if days:
            result[key] = [
                DatePoints(day, best.get(NORMAL), best.get(LOW))
                for day, best in sorted(days.items())
            ]
    return result


def series(days: Sequence[DatePoints], variant: str) -> list[Point]:
    """The points of one variant, oldest first; a normal-confidence point is always preferred."""
    if variant == N10:
        return [day.normal for day in days if day.normal is not None]
    if variant == N15:
        return [day.normal or day.low for day in days if day.normal or day.low]  # type: ignore[misc]
    raise ValueError(f"Unknown series {variant!r}.")


# Models. Each one gets only the history (points on or before the origin) and the target date.

Predict = Callable[[Sequence[Point], date, date], float | None]


@dataclass(frozen=True, slots=True)
class Model:
    name: str
    label: str
    trend: bool
    predict: Predict


def naive(history: Sequence[Point], origin: date, target: date) -> float | None:
    return history[-1].value


def last_points(count: int, summary: Callable[[list[float]], float]) -> Predict:
    def predict(history: Sequence[Point], origin: date, target: date) -> float | None:
        if len(history) < count:
            return None
        return summary([point.value for point in history[-count:]])

    return predict


def smoothing(alpha: float) -> Predict:
    def predict(history: Sequence[Point], origin: date, target: date) -> float | None:
        level = history[0].value
        for point in history[1:]:
            level = alpha * point.value + (1 - alpha) * level
        return level

    return predict


def current_range(history: Sequence[Point], config: ReplayConfig) -> list[Point]:
    """Points whose repetitions are close to those of the latest points (D4, repetition changes)."""
    reference = statistics.median_low(
        point.repetitions for point in history[-config.rep_reference_points :]
    )
    return [
        point for point in history if abs(point.repetitions - reference) <= config.rep_tolerance
    ]


def window(history: Sequence[Point], origin: date, days: int) -> list[Point]:
    """Points dated within the last ``days`` days up to and including the origin."""
    return [point for point in history if (origin - point.performed_on).days < days]


def least_squares(
    days: int, min_points: int, *, span_days: int = 0, rep_range: ReplayConfig | None = None
) -> Predict:
    def predict(history: Sequence[Point], origin: date, target: date) -> float | None:
        usable = current_range(history, rep_range) if rep_range is not None else history
        points = window(usable, origin, days)
        if len(points) < max(min_points, 2):
            return None
        if (points[-1].performed_on - points[0].performed_on).days < span_days:
            return None
        xs = [float((point.performed_on - origin).days) for point in points]
        ys = [point.value for point in points]
        mean_x, mean_y = statistics.fmean(xs), statistics.fmean(ys)
        spread = sum((x - mean_x) ** 2 for x in xs)
        slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True)) / spread
        return mean_y + slope * ((target - origin).days - mean_x)

    return predict


def theil_sen_line(points: Sequence[Point], origin: date) -> tuple[float, float]:
    """Median pairwise slope per day and the median intercept at the origin."""
    xs = [float((point.performed_on - origin).days) for point in points]
    ys = [point.value for point in points]
    slopes = [
        (ys[j] - ys[i]) / (xs[j] - xs[i])
        for i in range(len(points))
        for j in range(i + 1, len(points))
        if xs[j] != xs[i]
    ]
    slope = statistics.median(slopes)
    intercept = statistics.median(y - slope * x for x, y in zip(xs, ys, strict=True))
    return intercept, slope


def theil_sen(days: int, min_points: int) -> Predict:
    def predict(history: Sequence[Point], origin: date, target: date) -> float | None:
        points = window(history, origin, days)
        if len(points) < max(min_points, 2):
            return None
        intercept, slope = theil_sen_line(points, origin)
        return intercept + slope * (target - origin).days

    return predict


def holt(alpha: float, beta: float) -> Predict:
    """Holt's linear trend with the trend per day, so gaps of any length are handled."""

    def predict(history: Sequence[Point], origin: date, target: date) -> float | None:
        level, trend = history[0].value, 0.0
        previous = history[0].performed_on
        for point in history[1:]:
            gap = (point.performed_on - previous).days
            last_level = level
            level = alpha * point.value + (1 - alpha) * (level + trend * gap)
            trend = beta * (level - last_level) / gap + (1 - beta) * trend
            previous = point.performed_on
        return level + trend * (target - previous).days

    return predict


MODELS = (
    Model("naive", "Naive: the last point", False, naive),
    Model("median_3", "Median of the last 3 points", False, last_points(3, statistics.median)),
    Model("mean_3", "Mean of the last 3 points", False, last_points(3, statistics.fmean)),
    Model("ses_0.3", "Simple exponential smoothing, α 0.3", False, smoothing(0.3)),
    Model(
        "linear_56", "Least squares, last 56 days, ≥ 3 points (draft)", True, least_squares(56, 3)
    ),
    Model("linear_84", "Least squares, last 84 days, ≥ 6 points", True, least_squares(84, 6)),
    Model(
        "linear_84_range",
        "Least squares, last 84 days, ≥ 6 points in the current repetition range spanning "
        "≥ 42 days (`ast-forecast-v2`)",
        True,
        least_squares(
            DEFAULT_CONFIG.trend_days,
            DEFAULT_CONFIG.trend_points,
            span_days=DEFAULT_CONFIG.trend_span_days,
            rep_range=DEFAULT_CONFIG,
        ),
    ),
    Model("holt", "Holt, α 0.3, β 0.1 per day (draft)", True, holt(0.3, 0.1)),
    Model("theil_sen_84", "Theil–Sen, last 84 days, ≥ 6 points", True, theil_sen(84, 6)),
)
MODEL_NAMES = tuple(model.name for model in MODELS)
FLAT = tuple(model.name for model in MODELS if not model.trend)


def forecast(model: Model, history: Sequence[Point], origin: date, target: date) -> float | None:
    """A model's forecast for the target date from the history up to the origin, and nothing else."""
    if not history or any(point.performed_on > origin for point in history):
        raise ValueError("A forecast sees only points dated on or before its origin.")
    if target <= origin:
        raise ValueError("A forecast is for a date after its origin.")
    return model.predict(history, origin, target)


@dataclass(frozen=True, slots=True)
class Forecast:
    key: ComparisonKey
    variant: str
    horizon: int
    origin: date
    target: date
    observed: float
    target_repetitions: int
    target_confidence: str
    history_points: int
    # Whether the history in the trend window holds a low-confidence point.
    low_in_history: bool
    predictions: Mapping[str, float | None] = field(hash=False)

    def error(self, model: str) -> float | None:
        """Forecast minus observed, in percent of the observed value."""
        value = self.predictions[model]
        return None if value is None else 100 * (value - self.observed) / self.observed


def replay(
    points: Mapping[ComparisonKey, Sequence[DatePoints]],
    *,
    variant: str,
    config: ReplayConfig = DEFAULT_CONFIG,
    models: Sequence[Model] = MODELS,
) -> list[Forecast]:
    """Every origin of every group, each forecast made only from points up to its origin."""
    result: list[Forecast] = []
    for key in sorted(points, key=key_order):
        line = series(points[key], variant)
        for index, last in enumerate(line):
            if index + 1 < config.min_history_points:
                continue
            origin = last.performed_on
            history = line[: index + 1]
            later = line[index + 1 :]
            low = any(
                point.confidence == LOW for point in window(history, origin, config.measurable_days)
            )
            for horizon in config.horizons:
                first, end = (
                    origin + timedelta(days=horizon),
                    origin + timedelta(days=horizon + config.target_window_days),
                )
                target = next((p for p in later if first <= p.performed_on <= end), None)
                if target is None:
                    continue
                result.append(
                    Forecast(
                        key=key,
                        variant=variant,
                        horizon=horizon,
                        origin=origin,
                        target=target.performed_on,
                        observed=target.value,
                        target_repetitions=target.repetitions,
                        target_confidence=target.confidence,
                        history_points=len(history),
                        low_in_history=low,
                        predictions={
                            model.name: forecast(model, history, origin, target.performed_on)
                            for model in models
                        },
                    )
                )
    return result


# Summaries.


@dataclass(frozen=True, slots=True)
class Errors:
    n: int
    groups: int
    dates: int
    mae: float
    median: float
    p80: float
    bias: float


def nearest_rank(values: Sequence[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[max(1, math.ceil(share * len(ordered))) - 1]


def errors(forecasts: Sequence[Forecast], model: str) -> Errors | None:
    scored = [(item, item.error(model)) for item in forecasts]
    values = [(item, value) for item, value in scored if value is not None]
    if not values:
        return None
    absolute = [abs(value) for _, value in values]
    return Errors(
        n=len(values),
        groups=len({item.key for item, _ in values}),
        dates=len({item.target for item, _ in values}),
        mae=statistics.fmean(absolute),
        median=statistics.median(absolute),
        p80=nearest_rank(absolute, 0.8),
        bias=statistics.fmean(value for _, value in values),
    )


def common(forecasts: Iterable[Forecast], names: Iterable[str]) -> list[Forecast]:
    """Forecasts for which every named model gave a value, so the models are compared alike."""
    wanted = tuple(names)
    return [item for item in forecasts if all(item.predictions[n] is not None for n in wanted)]


def skill(forecasts: Sequence[Forecast], model: str, reference: str = "naive") -> float | None:
    """1 − MAE(model) / MAE(reference) on the forecasts both models gave."""
    shared = common(forecasts, (model, reference))
    mine, theirs = errors(shared, model), errors(shared, reference)
    if mine is None or theirs is None or theirs.mae == 0:
        return None
    return 1 - mine.mae / theirs.mae


@dataclass(frozen=True, slots=True)
class Gate:
    """Evidence gate (D5) of the trend at one horizon, on the user's pooled history."""

    horizon: int
    forecasts: int
    groups: int
    groups_with_minimum: int
    target_dates: int
    skill: float | None
    trend: Errors | None
    naive: Errors | None
    config: ReplayConfig

    @property
    def enough_forecasts(self) -> bool:
        return self.forecasts >= self.config.gate_forecasts

    @property
    def enough_groups(self) -> bool:
        return self.groups_with_minimum >= self.config.gate_groups

    @property
    def enough_dates(self) -> bool:
        return self.target_dates >= self.config.gate_target_dates

    @property
    def evidence(self) -> bool:
        """Enough evidence to judge the trend and to show past forecast error (D5, D6)."""
        return self.enough_forecasts and self.enough_groups and self.enough_dates

    @property
    def passes(self) -> bool:
        return self.evidence and self.skill is not None and self.skill >= self.config.gate_skill


def gate(
    forecasts: Sequence[Forecast], horizon: int, config: ReplayConfig = DEFAULT_CONFIG
) -> Gate:
    shared = common(
        (item for item in forecasts if item.horizon == horizon), ("naive", config.proposed_trend)
    )
    per_group = Counter(item.key for item in shared)
    return Gate(
        horizon=horizon,
        forecasts=len(shared),
        groups=len(per_group),
        groups_with_minimum=sum(n >= config.gate_group_forecasts for n in per_group.values()),
        target_dates=len({item.target for item in shared}),
        skill=skill(shared, config.proposed_trend),
        trend=errors(shared, config.proposed_trend),
        naive=errors(shared, "naive"),
        config=config,
    )


def measurable(line: Sequence[Point], as_of: date, config: ReplayConfig) -> bool:
    return len(window(line, as_of, config.measurable_days)) >= config.measurable_points


def trend_ready(line: Sequence[Point], as_of: date, config: ReplayConfig) -> bool:
    """The trend could be fitted on the history up to as_of."""
    usable = [point for point in line if point.performed_on <= as_of]
    if not usable:
        return False
    proposed = next(model for model in MODELS if model.name == config.proposed_trend)
    return proposed.predict(usable, as_of, as_of + timedelta(days=1)) is not None


def changes(values: Sequence[Point]) -> list[float]:
    """Relative change between consecutive points, in percent."""
    return [100 * (b.value - a.value) / a.value for a, b in zip(values, values[1:], strict=False)]


def noise_band(line: Sequence[Point]) -> float | None:
    """The group's median absolute change between consecutive points, in percent."""
    moves = changes(line)
    return statistics.median(abs(value) for value in moves) if moves else None


# Repetition ranges.

PROFILES: tuple[tuple[str, Callable[[float], float]], ...] = (
    ("Epley", lambda n: 1 + n / 30),
    ("Brzycki", lambda n: 36 / (37 - n)),
    ("Lombardi", lambda n: n**0.10),
)


def raw_at_constant_strength(
    profile: Callable[[float], float], repetitions: int, rir: int, strength: ModelConfig
) -> float | None:
    """AST's raw e1RM, as a share of a constant true maximum of 1, for a set at R reps and RIR r.

    The load is the one the profile gives for R + r repetitions to failure.
    """
    load = Decimal(1 / profile(repetitions + rir))
    estimate = estimate_e1rm(load, Decimal(repetitions), strength)
    return None if estimate is None else float(estimate.ensemble_kg)


@dataclass(frozen=True, slots=True)
class Pair:
    key: ComparisonKey
    change: float
    repetition_change: int
    confidence_changed: bool


def consecutive_pairs(
    points: Mapping[ComparisonKey, Sequence[DatePoints]], variant: str
) -> list[Pair]:
    result = []
    for key in sorted(points, key=key_order):
        line = series(points[key], variant)
        for a, b in zip(line, line[1:], strict=False):
            result.append(
                Pair(
                    key,
                    100 * (b.value - a.value) / a.value,
                    b.repetitions - a.repetitions,
                    a.confidence != b.confidence,
                )
            )
    return result


def low_against_normal(days: Sequence[DatePoints], within_days: int = 7) -> list[float]:
    """A low-confidence point against the nearest normal-confidence point within a week, in %."""
    normals = [day.normal for day in days if day.normal is not None]
    result = []
    for day in days:
        if day.low is None or day.normal is not None:
            continue
        near = [
            point
            for point in normals
            if 0 < abs((point.performed_on - day.performed_on).days) <= within_days
        ]
        if not near:
            continue
        closest = min(
            near,
            key=lambda point: (
                abs((point.performed_on - day.performed_on).days),
                point.performed_on,
            ),
        )
        result.append(100 * (day.low.value - closest.value) / closest.value)
    return result


# Report.


def pct(value: float | None, digits: int = 1) -> str:
    return "–" if value is None else f"{value:.{digits}f}"


def signed(value: float | None, digits: int = 1) -> str:
    return "–" if value is None else f"{value:+.{digits}f}"


def median_or_none(values: Iterable[float]) -> float | None:
    items = list(values)
    return statistics.median(items) if items else None


def yes(flag: bool) -> str:
    return "yes" if flag else "no"


def model_rows(forecasts: Sequence[Forecast], horizon: int) -> list[tuple[object, ...]]:
    at = common((item for item in forecasts if item.horizon == horizon), MODEL_NAMES)
    rows = []
    for model in MODELS:
        result = errors(at, model.name)
        if result is None:
            continue
        rows.append(
            (
                f"`{model.name}`",
                pct(result.mae),
                pct(result.median),
                pct(result.p80),
                signed(result.bias),
                signed(skill(at, model.name), 2) if model.name != "naive" else "–",
                result.n,
                result.groups,
                result.dates,
            )
        )
    return rows


def draft_reproduction(
    points: Mapping[ComparisonKey, Sequence[DatePoints]],
) -> list[tuple[object, ...]]:
    """The draft's exploration: kg errors, groups with ≥ 6 points in their whole history.

    That group filter looks at the whole history, so it selects with knowledge of the future; it is
    kept here only to reproduce the draft's figures.
    """
    names = ("naive", "mean_3", "linear_56", "ses_0.3", "holt")
    chosen = {key: days for key, days in points.items() if len(series(days, N10)) >= 6}
    draft = ReplayConfig(horizons=(14, 28, 56), min_history_points=4)
    forecasts = common(replay(chosen, variant=N10, config=draft), names)
    rows = []
    for name in names:
        cells: list[object] = [f"`{name}`"]
        for horizon in draft.horizons:
            at = [item for item in forecasts if item.horizon == horizon]
            kg = [abs(item.predictions[name] - item.observed) for item in at]  # type: ignore[operator]
            bias = [item.predictions[name] - item.observed for item in at]  # type: ignore[operator]
            rel = errors(at, name)
            cells += [
                pct(statistics.fmean(kg), 2) if kg else "–",
                signed(statistics.fmean(bias), 2) if bias else "–",
                pct(rel.mae if rel else None),
                len(at),
            ]
        rows.append(tuple(cells))
    return rows


def lag_profile(
    points: Mapping[ComparisonKey, Sequence[DatePoints]], variant: str, weeks: Iterable[int]
) -> list[tuple[object, ...]]:
    """Mean absolute change between any two points of a group h to h + 7 days apart."""
    rows = []
    for week in weeks:
        low, high = 7 * week, 7 * week + 7
        moves = [
            abs(100 * (b.value - a.value) / a.value)
            for key in points
            for line in (series(points[key], variant),)
            for i, a in enumerate(line)
            for b in line[i + 1 :]
            if low <= (b.performed_on - a.performed_on).days <= high
        ]
        rows.append((f"{low}–{high}", pct(statistics.fmean(moves)) if moves else "–", len(moves)))
    return rows


def shown_horizons(gates: Sequence[Gate]) -> tuple[int, ...]:
    """The stricter alternative to the gate per horizon: a horizon counts only when its gate and
    the gates of every shorter horizon pass.

    A trend that loses to naive at a short horizon but wins at a longer one may follow a training
    cycle rather than a lasting pace; this rule would not show it at either.
    """
    shown: list[int] = []
    for item in sorted(gates, key=lambda result: result.horizon):
        if not item.passes:
            break
        shown.append(item.horizon)
    return tuple(shown)


@dataclass(frozen=True, slots=True)
class Context:
    """What every section of the report reads."""

    points: Mapping[ComparisonKey, Sequence[DatePoints]]
    keys: tuple[ComparisonKey, ...]
    label: Callable[[ComparisonKey], str]
    forecasts: Mapping[str, list[Forecast]]
    as_of: date | None
    config: ReplayConfig
    strength: ModelConfig
    histories: Mapping[ComparisonKey, GroupHistory] | None = None
    phase: Callable[[date], str] | None = None


def render(
    points: Mapping[ComparisonKey, Sequence[DatePoints]],
    inputs: Inputs,
    manifest: Mapping[str, str],
    *,
    config: ReplayConfig = DEFAULT_CONFIG,
    strength: ModelConfig = DEFAULT_MODEL,
    phase: Callable[[date], str] | None = None,
    histories: Mapping[ComparisonKey, GroupHistory] | None = None,
) -> str:
    """The Markdown report. The same points and manifest always give the same text.

    ``histories`` are the product's group histories of the same observations; with them the report
    adds the stagnation section.
    """

    def label(key: ComparisonKey) -> str:
        return progression_replay.group_label(key, inputs)

    dates = [day.performed_on for days in points.values() for day in days]
    context = Context(
        points=points,
        keys=tuple(sorted(points, key=lambda key: (label(key), key_order(key)))),
        label=label,
        forecasts={variant: replay(points, variant=variant, config=config) for variant in VARIANTS},
        as_of=max(dates) if dates else None,
        config=config,
        strength=strength,
        histories=histories,
        phase=phase,
    )
    lines = header_section(context, manifest)
    lines += series_section(context)
    lines += models_section(context)
    lines += horizons_section(context, phase)
    lines += repetitions_section(context)
    lines += thresholds_section(context)
    lines += product_gates_section(context)
    lines += stagnation_section(context)
    return "\n".join(lines).rstrip("\n") + "\n"


def header_section(context: Context, manifest: Mapping[str, str]) -> list[str]:
    config, strength = context.config, context.strength
    lines = [
        "# Forecast replay",
        "",
        "A walk-forward replay of goal-forecast models on the session-best raw e1RM of every "
        "comparison group. At each origin date a model sees only the points dated on or before it; "
        "its forecast is compared with the first point dated from h to h + "
        f"{config.target_window_days} days later. Errors are forecast minus observed, in percent "
        "of the observed value, so groups with different loads are pooled only in percent. "
        "Generated by `research/forecast_replay.py`; the reading of the figures is in "
        "`docs/plans/V0.4.md`.",
        "",
    ]
    if manifest.get("input") == progression_replay.DEMO_LABEL:
        lines += [
            "The demo history is synthetic and periodized (research/demo-data.md), and its loads "
            "were derived with Epley, which AST's estimates share. The figures show the procedure "
            "and the behavior of the models on such a history; they are not evidence about real "
            "training or about which model is better for it.",
            "",
        ]
    lines += ["## Manifest", "", *table(("Field", "Value"), manifest.items())]
    lines += ["", "## Configuration", ""]
    lines += table(
        ("Parameter", "Value"),
        (
            ("Forecast rules", config.version),
            (
                "Strength model",
                f"{strength.version}; normal confidence up to "
                f"{strength.normal_max_effective_reps} repetitions, low up to "
                f"{strength.low_confidence_max_effective_reps}",
            ),
            ("Horizons h (days)", ", ".join(str(h) for h in config.horizons)),
            ("Target", f"first point dated from t + h to t + h + {config.target_window_days}"),
            ("Origins", f"every point with at least {config.min_history_points} points up to it"),
            (
                "Measurable",
                f"≥ {config.measurable_points} points in the last {config.measurable_days} days",
            ),
            (
                "Current repetition range",
                f"repetitions within ±{config.rep_tolerance} of the "
                f"median of the last {config.rep_reference_points} points",
            ),
            ("Trend", f"`{config.proposed_trend}`"),
            (
                "Gate",
                f"≥ {config.gate_forecasts} forecasts, ≥ {config.gate_groups} groups with "
                f"≥ {config.gate_group_forecasts} forecasts each, ≥ {config.gate_target_dates} "
                f"distinct target dates; trend MAE ≥ {config.gate_skill:.0%} below naive; judged "
                "per horizon (a stricter alternative also requires every shorter horizon)",
            ),
        ),
    )
    lines += ["", "### Models", ""]
    lines += table(
        ("Model", "Kind", "Definition"),
        ((f"`{model.name}`", "trend" if model.trend else "flat", model.label) for model in MODELS),
    )
    return lines


def series_section(context: Context) -> list[str]:
    config, as_of = context.config, context.as_of
    lines = [
        "",
        "## Series per group",
        "",
        "Points per training date. Low-only dates have no normal-confidence estimate, only one "
        "from 11–15 repetitions. The noise band is the median absolute change between "
        "consecutive normal-confidence points.",
        "",
    ]
    rows = []
    for key in context.keys:
        days = context.points[key]
        normal = series(days, N10)
        gaps = [
            (b.performed_on - a.performed_on).days for a, b in zip(days, days[1:], strict=False)
        ]
        rows.append(
            (
                context.label(key),
                len(normal),
                sum(day.normal is None and day.low is not None for day in days),
                f"{days[0].performed_on} to {days[-1].performed_on}",
                pct(median_or_none(gaps)),
                pct(noise_band(normal)),
                yes(measurable(normal, as_of, config)) if as_of else "–",
                yes(measurable(series(days, N15), as_of, config)) if as_of else "–",
            )
        )
    lines += table(
        (
            "Group",
            "Normal points",
            "Low-only dates",
            "Dates",
            "Median gap (days)",
            "Noise band (%)",
            f"Measurable on {as_of}, n ≤ 10",
            "n ≤ 15",
        ),
        rows,
    )
    pooled = median_or_none(
        abs(value) for key in context.keys for value in changes(series(context.points[key], N10))
    )
    lines += [
        "",
        f"Pooled median absolute change between consecutive points (n ≤ 10): {pct(pooled)}%.",
    ]
    return lines


def models_section(context: Context) -> list[str]:
    lines: list[str] = []
    for variant in VARIANTS:
        lines += [
            "",
            f"## Walk-forward comparison, {variant}",
            "",
            "Only forecasts for which every model gave a value, so each row is scored on the same "
            "forecasts. MAE, median and 80th percentile of the absolute error and the bias are in "
            "percent; skill is 1 − MAE / MAE of naive.",
        ]
        for horizon in context.config.horizons:
            lines += ["", f"### h = {horizon} days", ""]
            rows = model_rows(context.forecasts[variant], horizon)
            lines += (
                table(
                    (
                        "Model",
                        "MAE %",
                        "Median %",
                        "P80 %",
                        "Bias %",
                        "Skill",
                        "n",
                        "Groups",
                        "Target dates",
                    ),
                    rows,
                )
                if rows
                else ["No forecasts."]
            )
    return lines


def horizons_section(context: Context, phase: Callable[[date], str] | None) -> list[str]:
    trio = (14, 28, 56)
    lines = [
        "",
        "## Horizons on the same origins",
        "",
        "The 14, 28 and 56-day forecasts of origins that have a target at all three horizons, "
        "so the horizons are compared on the same origins and groups.",
        "",
    ]
    for variant in VARIANTS:
        by_origin: dict[tuple[ComparisonKey, date], dict[int, Forecast]] = defaultdict(dict)
        for item in context.forecasts[variant]:
            by_origin[(item.key, item.origin)][item.horizon] = item
        shared = [
            found[horizon]
            for found in by_origin.values()
            if all(h in found for h in trio)
            for horizon in trio
        ]
        rows = []
        for name in ("naive", "median_3", context.config.proposed_trend):
            cells: list[object] = [f"{variant}, `{name}`"]
            for horizon in trio:
                result = errors(
                    common((i for i in shared if i.horizon == horizon), MODEL_NAMES), name
                )
                cells += [pct(result.mae) if result else "–", result.n if result else 0]
            rows.append(tuple(cells))
        lines += table(
            ("Series, model", "14 d MAE %", "n", "28 d MAE %", "n", "56 d MAE %", "n"), rows
        )
        lines.append("")

    n10 = context.forecasts[N10]
    lines += [
        "### Per group, naive, n ≤ 10",
        "",
        "All forecasts at each horizon (not only common origins), to show how the mix of groups "
        "changes with the horizon.",
        "",
    ]
    rows = []
    for key in context.keys:
        cells = [context.label(key)]
        for horizon in trio:
            at = [item for item in n10 if item.key == key and item.horizon == horizon]
            result = errors(at, "naive")
            cells += [pct(result.mae) if result else "–", len(at)]
        rows.append(tuple(cells))
    lines += table(("Group", "14 d MAE %", "n", "28 d MAE %", "n", "56 d MAE %", "n"), rows)

    lines += [
        "",
        "### The draft's setup reproduced",
        "",
        "Errors in kg as in the draft: groups with at least 6 normal points in their whole history "
        "(a filter that knows the future, kept only for the reproduction), origins from the fourth "
        "point, forecasts every listed model gave.",
        "",
    ]
    columns = [f"{h} d {name}" for h in trio for name in ("MAE kg", "bias kg", "MAE %", "n")]
    lines += table(("Model", *columns), draft_reproduction(context.points))
    lines += [
        "",
        "### Change between any two points by distance",
        "",
        "Mean absolute relative change over every pair of points of a group whose dates are the "
        "given number of days apart, whatever the origin. It shows how the series itself moves "
        "with distance.",
        "",
    ]
    lines += table(
        ("Days apart", "Mean |change| % (n ≤ 10)", "Pairs"),
        lag_profile(context.points, N10, range(1, 13)),
    )
    if phase is None:
        return lines
    lines += [
        "",
        "### Naive error by training phase (demo plan)",
        "",
        "The demo plan's week type at the origin and at the target. The raw e1RM ignores RIR, "
        "so a deload week (90% of the load, RIR about 4) lowers it.",
        "",
    ]
    rows = []
    for horizon in trio:
        grouped: dict[tuple[str, str], list[Forecast]] = defaultdict(list)
        for item in n10:
            if item.horizon == horizon:
                grouped[(phase(item.origin), phase(item.target))].append(item)
        for (start, end), items in sorted(grouped.items()):
            result = errors(items, "naive")
            rows.append(
                (
                    horizon,
                    start,
                    end,
                    len(items),
                    pct(result.mae) if result else "–",
                    signed(result.bias) if result else "–",
                )
            )
    lines += table(("h", "Origin week", "Target week", "n", "Naive MAE %", "Bias %"), rows)
    return lines


def repetitions_section(context: Context) -> list[str]:
    config = context.config
    lines = [
        "",
        "## Repetition-range changes",
        "",
        "### At constant strength",
        "",
        "AST's raw e1RM of the best set, as a share of a constant true maximum, when that set has "
        "R repetitions at r repetitions in reserve. Each row assumes that the person's real "
        "repetition-maximum curve follows one published equation; real curves differ between "
        "people and exercises. A change of R at the same strength moves the estimate by the "
        "difference between the columns.",
        "",
    ]
    rows = []
    for name, profile in PROFILES:
        for rir in (0, 2):
            values = {
                reps: raw_at_constant_strength(profile, reps, rir, context.strength)
                for reps in (12, 10, 8, 5)
            }
            rows.append(
                (
                    name,
                    rir,
                    *(pct(values[reps], 3) for reps in (12, 10, 8, 5)),
                    *(
                        signed(100 * (values[reps] / values[12] - 1))  # type: ignore[operator]
                        for reps in (10, 8, 5)
                    ),
                )
            )
    lines += table(
        ("Profile", "RIR", "R 12", "R 10", "R 8", "R 5", "12 → 10 %", "12 → 8 %", "12 → 5 %"),
        rows,
    )

    pairs = consecutive_pairs(context.points, N15)
    lines += [
        "",
        "### Consecutive points, n ≤ 15",
        "",
        "Relative change between consecutive points, by the change of the best set's "
        "repetitions and by whether the confidence level changed (normal to low or back).",
        "",
    ]
    rows = []
    for title, chosen in (
        (
            "Repetitions within ±2, same confidence",
            [p for p in pairs if abs(p.repetition_change) <= 2 and not p.confidence_changed],
        ),
        (
            "Repetitions within ±2, confidence changed",
            [p for p in pairs if abs(p.repetition_change) <= 2 and p.confidence_changed],
        ),
        (
            "Repetitions changed by 3 or more, same confidence",
            [p for p in pairs if abs(p.repetition_change) > 2 and not p.confidence_changed],
        ),
        (
            "Repetitions changed by 3 or more, confidence changed",
            [p for p in pairs if abs(p.repetition_change) > 2 and p.confidence_changed],
        ),
        (
            "Fewer repetitions by 3 or more (e.g. 12 → 8–10)",
            [p for p in pairs if p.repetition_change <= -3],
        ),
        ("More repetitions by 3 or more", [p for p in pairs if p.repetition_change >= 3]),
    ):
        rows.append(
            (
                title,
                len(chosen),
                signed(median_or_none(p.change for p in chosen)),
                pct(median_or_none(abs(p.change) for p in chosen)),
            )
        )
    lines += table(("Pairs", "n", "Median change %", "Median |change| %"), rows)

    lines += [
        "",
        "### Low-confidence points against normal ones within a week",
        "",
        "A date with only a low-confidence point against the nearest normal-confidence point of "
        "the same group at most 7 days away.",
        "",
    ]
    rows = []
    for key in context.keys:
        offsets = low_against_normal(context.points[key])
        if offsets:
            rows.append(
                (
                    context.label(key),
                    len(offsets),
                    signed(statistics.median(offsets)),
                    pct(noise_band(series(context.points[key], N10))),
                )
            )
    lines += (
        table(("Group", "Pairs", "Median offset %", "Noise band %"), rows)
        if rows
        else ["No such pairs."]
    )

    lines += [
        "",
        "### The current-range filter",
        "",
        "Origins at which the filter left out at least one point of the trend window because its "
        f"repetitions were more than {config.rep_tolerance} from the median of the last "
        f"{config.rep_reference_points} points.",
        "",
    ]
    rows = []
    for variant in VARIANTS:
        origins = filtered = 0
        for key in context.keys:
            line = series(context.points[key], variant)
            for index in range(config.min_history_points - 1, len(line)):
                history = line[: index + 1]
                origin = history[-1].performed_on
                origins += 1
                kept = window(current_range(history, config), origin, config.trend_days)
                filtered += len(kept) < len(window(history, origin, config.trend_days))
        rows.append((variant, origins, filtered))
    lines += table(("Series", "Origins", "With a point left out"), rows)
    return lines


def thresholds_section(context: Context) -> list[str]:
    config, as_of = context.config, context.as_of
    lines = [
        "",
        "## Thresholds",
        "",
        "Groups and forecasts that pass each threshold. Measurability and the trend's own "
        f"requirement are judged on {as_of}, the last training date of the input. The gate pools "
        "the forecasts at one horizon for which both naive and the trend gave a value. "
        "Past error is shown only with enough evidence, for the trend only where it is shown.",
        "",
    ]
    for variant in VARIANTS:
        lines_by_key = {key: series(context.points[key], variant) for key in context.keys}
        with_points = [key for key in context.keys if lines_by_key[key]]
        lines += [f"### {variant}", ""]
        lines += table(
            ("Threshold", "Groups"),
            (
                ("With at least one point", len(with_points)),
                (
                    f"Measurable (≥ {config.measurable_points} points in "
                    f"{config.measurable_days} days)",
                    sum(measurable(lines_by_key[k], as_of, config) for k in with_points)
                    if as_of
                    else 0,
                ),
                (
                    "Trend can be fitted (current repetition range, span)",
                    sum(trend_ready(lines_by_key[k], as_of, config) for k in with_points)
                    if as_of
                    else 0,
                ),
            ),
        )
        gates = [gate(context.forecasts[variant], h, config) for h in config.horizons]
        shown = shown_horizons(gates)
        rows = [
            (
                result.horizon,
                f"{result.forecasts} ({yes(result.enough_forecasts)})",
                result.groups,
                f"{result.groups_with_minimum} ({yes(result.enough_groups)})",
                f"{result.target_dates} ({yes(result.enough_dates)})",
                signed(result.skill, 2),
                yes(result.passes),
                yes(result.horizon in shown),
                f"{pct(result.naive.median)} / {pct(result.naive.p80)}"
                if result.evidence and result.naive
                else "–",
                f"{pct(result.trend.median)} / {pct(result.trend.p80)}"
                if result.passes and result.trend
                else "–",
            )
            for result in gates
        ]
        lines += [""]
        lines += table(
            (
                "h",
                f"Forecasts (≥ {config.gate_forecasts})",
                "Groups",
                f"Groups with ≥ {config.gate_group_forecasts}",
                f"Target dates (≥ {config.gate_target_dates})",
                "Skill",
                "Trend shown (gate passes)",
                "Shorter horizons pass too",
                "Past error, naive: median / P80 %",
                "Past error, trend: median / P80 %",
            ),
            rows,
        )
        pooled = common(context.forecasts[variant], ("naive", config.proposed_trend))
        counts = Counter((item.key, item.horizon) for item in pooled)
        rows = [
            (context.label(key), *(counts[(key, h)] for h in config.horizons))
            for key in context.keys
            if any(counts[(key, h)] for h in config.horizons)
        ]
        lines += ["", f"Forecasts per group ({variant}, naive and trend both given):", ""]
        lines += table(("Group", *(f"{h} d" for h in config.horizons)), rows) if rows else ["None."]
        lines.append("")
    return lines


STATE_ORDER = (
    StagnationState.STALLED,
    StagnationState.LOWER,
    StagnationState.NOT_STALLED,
    StagnationState.NOT_ASSESSED,
)
REASON_ORDER = (
    "no_estimate",
    "rep_range_changed",
    "few_sessions",
    "no_recent_session",
    "after_break",
    "inconsistent_history",
    "no_level_before",
)


def reference_dates(as_of: date, first: date, step_days: int = 7) -> list[date]:
    """Every step_days back from as_of, down to the first training date, oldest first."""
    result = []
    day = as_of
    while day >= first:
        result.append(day)
        day -= timedelta(days=step_days)
    return result[::-1]


def product_gates_section(context: Context) -> list[str]:
    """The product's evidence gates (`ast_app.forecasting.evaluate_gates`) per confidence class."""
    histories, as_of = context.histories, context.as_of
    if histories is None or as_of is None:
        return []
    config = DEFAULT_FORECAST_CONFIG
    gate_set = evaluate_gates({key: item.days for key, item in histories.items()}, as_of, config)
    lines = [
        "## Product gates",
        "",
        "The gates the goal page uses on "
        f"{as_of} (`ast_app.forecasting.evaluate_gates`, DECISIONS 066), one table per confidence "
        "class. Only origins whose own point is in their current repetition range, whose noise "
        f"band is at most {config.stagnation_max_noise_pct:g}% and whose trend can be fitted give "
        "forecasts; a target is the first point of the origin's range dated h to "
        f"h + {config.target_window_days} days later. The trend passes with skill ≥ "
        f"{config.gate_skill:.2f} against both naive and the median of "
        f"{config.level_points}. The thresholds were not tuned to these figures.",
        "",
    ]
    for name, gates in (
        ("normal", gate_set.normal),
        ("low-confidence fallback", gate_set.fallback),
    ):
        rows = [
            (
                item.horizon,
                item.forecasts,
                f"{item.groups_with_minimum} / {item.groups}",
                item.target_dates,
                signed(item.skill, 2),
                signed(item.skill_median, 2),
                yes(item.evidence),
                yes(item.passes),
                f"{pct(item.median.median_pct)} / {pct(item.median.p80_pct)}"
                if item.evidence and item.median
                else "–",
                f"{pct(item.trend.median_pct)} / {pct(item.trend.p80_pct)}"
                if item.passes and item.trend
                else "–",
            )
            for item in gates.by_horizon
        ]
        lines += [f"### {name.capitalize()}", ""]
        lines += table(
            (
                "h",
                "Forecasts",
                f"Groups with ≥ {config.gate_group_forecasts} / groups",
                "Target dates",
                "Skill vs naive",
                "Skill vs median of 3",
                "Evidence",
                "Trend shown",
                "Past error, median of 3: median / P80 %",
                "Past error, trend: median / P80 %",
            ),
            rows,
        )
        lines.append("")
    return lines


def stagnation_section(context: Context) -> list[str]:
    """The product's stagnation state of every active group, assessed every 7 days."""
    histories, as_of = context.histories, context.as_of
    if histories is None or as_of is None:
        return []
    config = DEFAULT_FORECAST_CONFIG
    first = min(day for item in histories.values() for day in item.training_dates)
    dates = reference_dates(as_of, first)
    keys = sorted(histories, key=lambda key: (context.label(key), key_order(key)))
    assessed = {
        key: [
            assess_stagnation(histories[key], day, config)
            for day in dates
            if is_active(histories[key], day, config)
        ]
        for key in keys
    }
    lines = [
        "## Stagnation",
        "",
        "The stagnation state of `ast-forecast-v2` (`ast_app.forecasting.assess_stagnation`, "
        'METHODOLOGY "V0.4 goal forecasting") of every active group, assessed every 7 days '
        f"back from {as_of} as Next session would show it on that day. A noise band above "
        f'{config.stagnation_max_noise_pct:g}% gives "not assessed" (`inconsistent_history`), '
        'never "stalled" or "lower".',
        "",
    ]
    pooled = Counter((item.state, item.reason) for results in assessed.values() for item in results)
    in_deload = Counter(
        (item.state, item.reason)
        for results in assessed.values()
        for item in results
        if context.phase is not None and context.phase(item.as_of) == "deload"
    )
    rows = []
    for state in STATE_ORDER:
        reasons = REASON_ORDER if state == StagnationState.NOT_ASSESSED else (None,)
        for reason in reasons:
            count = pooled[(state, reason)]
            if state == StagnationState.NOT_ASSESSED and not count:
                continue
            row: tuple[object, ...] = (state.value, reason or "–", count)
            if context.phase is not None:
                row += (in_deload[(state, reason)],)
            rows.append(row)
    header: tuple[str, ...] = ("State", "Reason", "Group-dates")
    if context.phase is not None:
        header += ("Of which in deload weeks",)
    lines += table(header, rows)
    rows = []
    for key in keys:
        results = assessed[key]
        if not results:
            continue
        counts = Counter(item.state for item in results)
        last = results[-1]
        bands = [item.noise_band_pct for item in results if item.noise_band_pct is not None]
        rows.append(
            (
                context.label(key),
                len(results),
                *(counts[state] for state in STATE_ORDER),
                f"{last.state.value} ({last.reason})" if last.reason else last.state.value,
                pct(max(bands)) if bands else "–",
            )
        )
    lines += ["", f"Per group (states on the {len(dates)} reference dates when it was active):", ""]
    lines += table(
        (
            "Group",
            "Dates active",
            "Stalled",
            "Lower",
            "Not stalled",
            "Not assessed",
            f"On {as_of}",
            "Largest noise band (%)",
        ),
        rows,
    )
    lines.append("")
    return lines


# Running.


def demo_phase(module: ModuleType) -> Callable[[date], str]:
    """The demo plan's week type on a date: deload, break or training."""
    first_monday = module.DEFAULT_END - timedelta(
        days=module.DEFAULT_END.weekday(), weeks=len(module.PLAN) - 1
    )

    def phase(day: date) -> str:
        week = (day - first_monday).days // 7
        plan = module.PLAN[week] if 0 <= week < len(module.PLAN) else module.BREAK
        if plan is None:
            return "deload"
        if plan == module.BREAK:
            return "break"
        return "training"

    return phase


def run(
    database: Path | None, output: Path, *, user_id: str, settings: Settings | None = None
) -> Path:
    settings = settings or Settings()
    output = check_output(output, private=database is not None, database=database)
    strength = ModelConfig(body_mass_max_age_days=settings.body_mass_max_age_days)
    phase = None
    with tempfile.TemporaryDirectory(prefix="ast-forecast-") as folder:
        if database is None:
            demo = progression_replay.seed_demo_module()
            source = Path(folder) / "ast-demo.sqlite3"
            demo.create_demo_database(source)
            manifest = {
                "input": progression_replay.DEMO_LABEL,
                "seed": str(demo.DEFAULT_SEED),
                "end date": demo.DEFAULT_END.isoformat(),
            }
            phase = demo_phase(demo)
        else:
            source = database
            manifest = {"input": progression_replay.OWN_LABEL}
        engine = progression_replay.read_only_engine(source)
        try:
            observations, inputs = progression_replay.load_inputs(
                engine, user_id=user_id, settings=settings
            )
        finally:
            engine.dispose()
    manifest |= {
        "strength model": strength.version,
        "base commit (HEAD)": progression_replay.commit(),
    }
    points = session_points(observations, body_mass=inputs.body_mass, strength=strength)
    histories = build_histories(observations, body_mass=inputs.body_mass, strength=strength)
    report = render(points, inputs, manifest, strength=strength, phase=phase, histories=histories)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding="utf-8", newline="\n")
    return output


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--database", type=Path, help="SQLite database to replay (read-only)")
    parser.add_argument("--output", type=Path, help="Markdown report to write")
    options = parser.parse_args(argv)
    default = DEMO_REPORT if options.database is None else PRIVATE_REPORT
    written = run(options.database, options.output or default, user_id=current_user_id())
    print(f"Wrote {written}.")


if __name__ == "__main__":
    main()
