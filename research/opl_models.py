"""The forecasts of the OpenPowerlifting study (openpowerlifting-protocol.md, question 2).

Everything is on ln(result). A forecast sees only the results up to its origin; what is fitted is
fitted on the training origins alone.
"""

from dataclasses import dataclass, field

import numpy as np
import opl_data as data
from opl_origins import HORIZONS, History, Table, eligible, first_in_window, history, next_result
from scipy.optimize import minimize
from sklearn.ensemble import HistGradientBoostingRegressor

CANDIDATES = ("last_pace", "mean_pace", "blend", "trees")
BESIDE = ("median_3", "last_pace_from_last", "last_two")
MODELS = ("no_change", *CANDIDATES, *BESIDE)
EXPERIENCE = (1, 2, 3, 5, 8)
AGES = (18, 24, 35, 45, 55)
MIDDLE = {horizon: horizon / 12 for horizon in HORIZONS}  # years


@dataclass(frozen=True)
class Choice:
    """One way to do the study. The defaults are the main analysis."""

    name: str = "main"
    source: str = "raw"
    outcome: str = "total"
    window: int = 730
    minimum: int = 3
    target: str = "next"  # or "window": the first result in the window of each horizon
    nominal: bool = False  # the forecast is told 3, 6 or 12 months instead of the exact date
    each_forecast: bool = False  # every forecast with the same weight instead of every person
    results: str = ""  # which results are kept: "tested", "not_numbered"
    pairs: str = ""  # which forecasts are kept, see ``keep``


@dataclass(frozen=True)
class Pairs:
    """Forecast origins with their targets, one line each."""

    table: Table
    found: History
    origin: np.ndarray
    target: np.ndarray
    horizon: np.ndarray
    delta: np.ndarray  # years
    y: np.ndarray  # ln of the results of the window, (n, LAGS)
    x: np.ndarray  # their time in years, 0 at the origin and negative before it
    inside: np.ndarray
    actual: np.ndarray  # ln of the target
    weight: np.ndarray
    level: np.ndarray  # mean Dots of the earlier results of the window
    line: dict[str, np.ndarray] = field(default_factory=dict)

    @property
    def person(self) -> np.ndarray:
        return self.table.person[self.origin]

    def of(self, name: str) -> np.ndarray:
        return self.table.columns[name][self.origin]

    def take(self, mask: np.ndarray) -> "Pairs":
        chosen = np.flatnonzero(mask) if mask.dtype == bool else mask
        parts = {
            name: getattr(self, name)[chosen]
            for name in ("origin target horizon delta y x inside actual weight level".split())
        }
        line = {name: values[chosen] for name, values in self.line.items()}
        return Pairs(self.table, self.found, line=line, **parts)


def equal_people(person: np.ndarray, group: np.ndarray) -> np.ndarray:
    """Weights that sum to one for each person within each group (here: horizon)."""
    if len(person) == 0:
        return np.zeros(0)
    _, inverse, counts = np.unique(
        person.astype(np.int64) * 100 + group, return_inverse=True, return_counts=True
    )
    return 1 / counts[inverse]


def percent(forecast: np.ndarray, actual: np.ndarray) -> np.ndarray:
    """The error of a forecast in percent of the result; both are given as ln."""
    return 100 * np.expm1(forecast - actual)


def straight_line(y: np.ndarray, x: np.ndarray, inside: np.ndarray) -> dict[str, np.ndarray]:
    """Least squares through the results of each window, with the standard error of the slope."""
    n = inside.sum(1)
    mean_x, mean_y = (x * inside).sum(1) / n, (y * inside).sum(1) / n
    dx, dy = (x - mean_x[:, None]) * inside, (y - mean_y[:, None]) * inside
    spread = (dx**2).sum(1)
    slope = (dx * dy).sum(1) / spread
    rest = ((dy - slope[:, None] * dx) ** 2).sum(1)
    error = np.sqrt(rest / np.maximum(n - 2, 1) / spread)
    return {"slope": slope, "error": error, "now": mean_y - slope * mean_x, "n": n}


def median_of_3(y: np.ndarray, inside: np.ndarray) -> np.ndarray:
    three = np.where(inside[:, :3], y[:, :3], np.nan)
    return np.nanmedian(three, axis=1)


def make_pairs(table: Table, choice: Choice, first: int, last: int) -> Pairs:
    """Every origin dated ``first`` to ``last`` with a target in the window of a horizon."""
    found = history(table, choice.window)
    usable = eligible(found) & (found.count >= choice.minimum)
    usable &= (table.t >= first) & (table.t <= last)
    origins, targets, horizons = [], [], []
    following = next_result(table)
    for horizon, (low, high) in HORIZONS.items():
        target = following if choice.target == "next" else first_in_window(table, horizon)
        gap = np.where(target >= 0, table.t[target] - table.t, -1)
        rows = np.flatnonzero(usable & (gap >= low) & (gap <= high))
        origins.append(rows)
        targets.append(target[rows])
        horizons.append(np.full(len(rows), horizon))
    origin, target = np.concatenate(origins), np.concatenate(targets)
    horizon = np.concatenate(horizons)
    order = np.lexsort((horizon, origin))
    origin, target, horizon = origin[order], target[order], horizon[order]
    value = np.log(table.columns[choice.outcome])
    inside = found.inside[origin]
    index = found.index[origin]
    dots = np.where(inside, table.columns["dots"][index], 0)
    y = np.where(inside, value[index], 0)
    x = -found.ago[origin]
    delta = (table.t[target] - table.t[origin]) / data.YEAR
    if choice.nominal:
        delta = np.array([MIDDLE[int(item)] for item in horizon])
    pairs = Pairs(
        table,
        found,
        origin,
        target,
        horizon,
        delta,
        y,
        x,
        inside,
        value[target],
        np.ones(len(origin)),
        dots[:, 1:].sum(1) / np.maximum(inside[:, 1:].sum(1), 1),
        straight_line(y, x, inside) if len(origin) else {},
    )
    pairs = keep(pairs, choice)
    weight = (
        np.ones(len(pairs.origin))
        if choice.each_forecast
        else equal_people(pairs.person, pairs.horizon)
    )
    return Pairs(**{**pairs.__dict__, "weight": weight})


def keep(pairs: Pairs, choice: Choice) -> Pairs:
    """The alternative choices that leave out forecasts, some of them by looking at the target."""
    columns, origin, target = pairs.table.columns, pairs.origin, pairs.target
    if choice.pairs == "same_weight":
        change = np.log(columns["weight"][target] / columns["weight"][origin])
        return pairs.take(np.abs(change) <= np.log(1.03))
    if choice.pairs == "no_jump":
        return pairs.take(np.abs(pairs.actual - pairs.y[:, 0]) <= np.log(1.25))
    if choice.pairs == "good_attempts":
        made = columns["made"].astype(float)
        return pairs.take((made[origin] >= 7) & (made[target] >= 7))
    if choice.pairs == "adults":
        return pairs.take(columns["age"][origin].astype(float) >= 24)
    if choice.pairs == "from_2024":
        # Only the test has origins from 2023 on; the training stays whole.
        early = pairs.table.t[origin] < data.day(data.CUTOFF)
        return pairs.take(early | (pairs.table.t[origin] >= data.day("2024-01-01")))
    return pairs


# --- the mean pace of similar people ---------------------------------------------------------


def bands(values: np.ndarray, edges: tuple[float, ...]) -> np.ndarray:
    """The band of each value, 0 for the lowest; -1 when unknown."""
    values = values.astype(float)
    return np.where(np.isnan(values), -1, np.searchsorted(edges, values, side="right"))


def level_cuts(level: np.ndarray, female: np.ndarray) -> dict[bool, tuple[float, ...]]:
    return {sex: tuple(np.quantile(level[female == sex], (1 / 3, 2 / 3))) for sex in (False, True)}


def level_bands(
    level: np.ndarray, female: np.ndarray, cuts: dict[bool, tuple[float, ...]]
) -> np.ndarray:
    return np.where(female, bands(level, cuts[True]), bands(level, cuts[False]))


def similar(pairs: Pairs, cuts: dict[bool, tuple[float, ...]]) -> np.ndarray:
    """Zeros and ones: woman, band of experience, of age (or unknown) and of level."""
    female = pairs.of("female").astype(bool)
    experience = bands(pairs.of("experience"), (2, 4))
    age = bands(pairs.of("age"), AGES)
    level = level_bands(pairs.level, female, cuts)
    columns = [np.ones(len(female)), female]
    columns += [experience == band for band in (1, 2)]
    columns += [age == band for band in (-1, 0, 1, 3, 4, 5)]  # 24 to 34 is the reference
    columns += [level == band for band in (1, 2)]
    return np.column_stack(columns).astype(float)


@dataclass(frozen=True)
class MeanPace:
    cuts: dict[bool, tuple[float, ...]]
    effects: np.ndarray

    @classmethod
    def fit(cls, pairs: Pairs) -> "MeanPace":
        cuts = level_cuts(pairs.level, pairs.of("female").astype(bool))
        design = similar(pairs, cuts) * pairs.delta[:, None]
        root = np.sqrt(pairs.weight)
        effects, *_ = np.linalg.lstsq(
            design * root[:, None], (pairs.actual - pairs.y[:, 0]) * root, rcond=None
        )
        return cls(cuts, effects)

    def pace(self, pairs: Pairs) -> np.ndarray:
        return similar(pairs, self.cuts) @ self.effects


# --- the blend of the own and the mean pace --------------------------------------------------


@dataclass(frozen=True)
class Blend:
    """Result = strength + noise. Strength moves with a personal pace and wanders at random.

    ``noise`` is the variance of one result, ``wander`` the variance a year of the random part and
    ``pace`` the variance of the personal pace around the mean pace of similar people. Only
    differences between results are used, so the level of the person needs no assumption.
    """

    noise: float
    wander: float
    pace: float

    def parts(self, pairs: Pairs, mean: np.ndarray):
        both = pairs.inside[:, 1:]
        gaps = np.where(both, pairs.x[:, :-1] - pairs.x[:, 1:], 0)
        steps = np.where(both, pairs.y[:, :-1] - pairs.y[:, 1:], 0) - mean[:, None] * gaps
        n = gaps.shape[1]
        cover = self.pace * gaps[:, :, None] * gaps[:, None, :]
        diagonal = np.arange(n)
        cover[:, diagonal, diagonal] += np.where(both, 2 * self.noise + self.wander * gaps, 1)
        neighbours = np.where(both[:, 1:], -self.noise, 0)
        cover[:, diagonal[1:], diagonal[:-1]] += neighbours
        cover[:, diagonal[:-1], diagonal[1:]] += neighbours
        ahead = self.pace * pairs.delta[:, None] * gaps
        ahead[:, 0] -= self.noise
        spread = 2 * self.noise + self.wander * pairs.delta + self.pace * pairs.delta**2
        return steps, cover, ahead, spread

    def change(self, pairs: Pairs, mean: np.ndarray) -> np.ndarray:
        """The expected change from the last result to the target."""
        steps, cover, ahead, _ = self.parts(pairs, mean)
        share = np.linalg.solve(cover, ahead[:, :, None])[:, :, 0]
        return mean * pairs.delta + (share * steps).sum(1)

    def loss(self, pairs: Pairs, mean: np.ndarray) -> float:
        """Minus the log likelihood of the window and the target together."""
        steps, cover, ahead, spread = self.parts(pairs, mean)
        lower = np.linalg.cholesky(cover)
        first = np.linalg.solve(lower, steps[:, :, None])[:, :, 0]
        share = np.linalg.solve(lower, ahead[:, :, None])[:, :, 0]
        rest = spread - (share**2).sum(1)
        off = pairs.actual - pairs.y[:, 0] - mean * pairs.delta - (share * first).sum(1)
        logs = np.log(np.diagonal(lower, axis1=1, axis2=2)).sum(1)
        total = logs + (first**2).sum(1) / 2 + np.log(rest) / 2 + off**2 / rest / 2
        return float(total.mean())

    @classmethod
    def fit(cls, pairs: Pairs, mean: np.ndarray, seed: int) -> "Blend":
        """Maximum likelihood on one origin of each person, chosen at random."""
        order = np.random.default_rng(seed).permutation(len(pairs.origin))
        _, first = np.unique(pairs.person[order], return_index=True)
        rows = np.sort(order[first])
        chosen, paces = pairs.take(rows), mean[rows]
        found = minimize(
            lambda logs: cls(*np.exp(logs)).loss(chosen, paces),
            np.log([0.0015, 0.003, 0.001]),
            method="L-BFGS-B",
            options={"ftol": 1e-10},
        )
        return cls(*(float(item) for item in np.exp(found.x)))


# --- one simple model of machine learning ----------------------------------------------------


def features(pairs: Pairs, mean: np.ndarray) -> tuple[np.ndarray, list[str]]:
    """What the trees see: only the window, the person at the origin and the time to the target."""
    y, x, inside = pairs.y, pairs.x, pairs.inside
    last = y[:, 0]
    back = {
        f"change_{lag}": np.where(inside[:, lag], last - y[:, lag], np.nan) for lag in (1, 2, 3)
    }
    ago = {f"ago_{lag}": np.where(inside[:, lag], -x[:, lag], np.nan) for lag in (1, 2, 3)}
    weights = pairs.table.columns["weight"]
    index = pairs.found.index[pairs.origin]
    oldest = index[np.arange(len(index)), pairs.line["n"] - 1]
    made = pairs.table.columns["made"].astype(float)
    best = np.where(inside, y, -np.inf).max(1)
    found = {
        "delta": pairs.delta,
        **back,
        **ago,
        "slope": pairs.line["slope"],
        "slope_error": pairs.line["error"],
        "line_minus_last": pairs.line["now"] - last,
        "median_minus_last": median_of_3(y, inside) - last,
        "best_minus_last": best - last,
        "results": pairs.line["n"],
        "span": -x.min(1),
        "level": pairs.level,
        "last": last,
        "female": pairs.of("female"),
        "age": pairs.of("age"),
        "experience": pairs.of("experience"),
        "weight": weights[pairs.origin],
        "weight_change": np.log(weights[pairs.origin] / weights[index[:, 1]]),
        "weight_change_window": np.log(weights[pairs.origin] / weights[oldest]),
        "made": made[pairs.origin],
        "made_before": made[index[:, 1]],
        "mean_pace": mean,
    }
    return np.column_stack([values.astype(float) for values in found.values()]), list(found)


@dataclass(frozen=True)
class Trees:
    leaves: int = 8
    smallest: int = 100
    rounds: int = 200

    def fit(self, design: np.ndarray, change: np.ndarray, weight: np.ndarray, seed: int):
        model = HistGradientBoostingRegressor(
            loss="absolute_error",
            learning_rate=0.05,
            max_leaf_nodes=self.leaves,
            min_samples_leaf=self.smallest,
            max_iter=self.rounds,
            early_stopping=False,
            random_state=seed,
        )
        return model.fit(design, change, sample_weight=weight)


GRID = [Trees(a, b, c) for a in (8, 31) for b in (100, 500) for c in (200, 500)]


# --- all of them -----------------------------------------------------------------------------


@dataclass(frozen=True)
class Fitted:
    mean: MeanPace
    blend: Blend
    trees: object

    @classmethod
    def fit(cls, pairs: Pairs, trees: Trees, seed: int) -> "Fitted":
        mean = MeanPace.fit(pairs)
        paces = mean.pace(pairs)
        design, _ = features(pairs, paces)
        return cls(
            mean,
            Blend.fit(pairs, paces, seed),
            trees.fit(design, pairs.actual - pairs.y[:, 0], pairs.weight, seed),
        )

    def forecast(self, pairs: Pairs) -> dict[str, np.ndarray]:
        paces = self.mean.pace(pairs)
        design, _ = features(pairs, paces)
        last = pairs.y[:, 0]
        return simple(pairs) | {
            "mean_pace": last + paces * pairs.delta,
            "blend": last + self.blend.change(pairs, paces),
            "trees": last + self.trees.predict(design),
        }


def simple(pairs: Pairs) -> dict[str, np.ndarray]:
    """The forecasts that need no training."""
    last, delta, line = pairs.y[:, 0], pairs.delta, pairs.line
    two = (last - pairs.y[:, 1]) / np.maximum(-pairs.x[:, 1], 1 / data.YEAR)
    return {
        "no_change": last,
        "last_pace": line["now"] + line["slope"] * delta,
        "median_3": median_of_3(pairs.y, pairs.inside),
        "last_pace_from_last": last + line["slope"] * delta,
        "last_two": last + two * delta,
    }


def crossed(pairs: Pairs, trees: Trees, seed: int) -> dict[str, np.ndarray]:
    """The forecasts for each fifth of the people, fitted on the other four."""
    fold = pairs.of("fifth")
    found = {name: np.full(len(pairs.origin), np.nan) for name in MODELS}
    for part in range(5):
        here = fold == part
        if not here.any():
            continue
        fitted = Fitted.fit(pairs.take(~here), trees, seed)
        for name, values in fitted.forecast(pairs.take(here)).items():
            found[name][here] = values
    return found
