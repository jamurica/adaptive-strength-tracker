"""Errors, intervals and their uncertainty for the OpenPowerlifting study.

Uncertainty is always over people: a bootstrap sample draws people with all their forecasts.
"""

import numpy as np
from opl_models import CANDIDATES, MODELS, Pairs, equal_people, percent
from opl_origins import HORIZONS

SAMPLES = 2000
SEED = 20261230
SMALLEST_CELL = 50  # people; smaller groups are not written
BETTER = 0.10
MORE_OVERESTIMATES = 2.0  # points
TOO_HIGH = 5.0  # percent
COVERED = (77.0, 83.0)


def by_person(person: np.ndarray, values: np.ndarray) -> np.ndarray:
    """Sums of the columns of ``values`` for each person."""
    _, inverse = np.unique(person, return_inverse=True)
    values = values.reshape(len(person), -1)
    size = inverse.max() + 1 if len(inverse) else 0
    return np.column_stack(
        [np.bincount(inverse, values[:, column], size) for column in range(values.shape[1])]
    )


def resampled(
    sums: np.ndarray, samples: int = SAMPLES, seed: int = SEED, block: int = 25
) -> np.ndarray:
    """Column totals of ``samples`` draws of people with replacement, (samples, columns)."""
    rng = np.random.default_rng(seed)
    n, found = len(sums), []
    for at in range(0, samples, block):
        size = min(block, samples - at)
        drawn = rng.integers(0, n, (size, n)) + n * np.arange(size)[:, None]
        times = np.bincount(drawn.ravel(), minlength=size * n).reshape(size, n)
        found.append(times.astype(float) @ sums)
    return np.vstack(found)


def limits(values: np.ndarray) -> list[float]:
    return [float(item) for item in np.quantile(values, (0.025, 0.975))]


def quantile(values: np.ndarray, weight: np.ndarray, share: float) -> float:
    order = np.argsort(values)
    reached = np.cumsum(weight[order]) / weight.sum()
    return float(values[order][min(np.searchsorted(reached, share), len(values) - 1)])


def spreads(pairs: Pairs, forecasts: dict[str, np.ndarray]) -> dict[int, dict[str, tuple]]:
    """The 10th and 90th percentile of actual minus forecast (ln) of each model and horizon."""
    found: dict[int, dict[str, tuple]] = {}
    for horizon in HORIZONS:
        here = pairs.horizon == horizon
        found[horizon] = {
            name: tuple(
                quantile((pairs.actual - values)[here], pairs.weight[here], share)
                for share in (0.1, 0.9)
            )
            for name, values in forecasts.items()
        }
    return found


def label(skill: float, low: float, high: float, more_too_high: float) -> str:
    if low > 0 and skill >= BETTER:
        return "better" if more_too_high <= MORE_OVERESTIMATES else "better, but too high too often"
    if low > 0:
        return "real but small"
    return "worse" if high < 0 else "no difference"


def judge(
    pairs: Pairs,
    forecasts: dict[str, np.ndarray],
    spread: dict[int, dict[str, tuple]] | None = None,
    samples: int = SAMPLES,
) -> dict:
    """Every measure of the protocol for each horizon and model."""
    names = [name for name in MODELS if name in forecasts]
    result: dict = {}
    for horizon in HORIZONS:
        here = pairs.horizon == horizon
        person, weight = pairs.person[here], pairs.weight[here]
        people = len(np.unique(person))
        if people < SMALLEST_CELL:
            continue
        actual = pairs.actual[here]
        error = np.column_stack([percent(forecasts[name][here], actual) for name in names])
        size, high = np.abs(error), np.maximum(error, 0)
        too_high = 100.0 * (error > TOO_HIGH)
        columns = [size, high, too_high, error]
        if spread is not None:
            low_end = np.array([spread[horizon][name][0] for name in names])
            high_end = np.array([spread[horizon][name][1] for name in names])
            off = actual[:, None] - np.column_stack([forecasts[name][here] for name in names])
            columns.append(100.0 * ((off >= low_end) & (off <= high_end)))
        k = len(names)
        sums = by_person(
            person, np.column_stack([*columns, np.ones(len(person))]) * weight[:, None]
        )
        total = sums.sum(0)
        mean = total[:-1] / total[-1]
        draws = resampled(sums, samples)
        drawn = draws[:, :-1] / draws[:, -1:]
        models = {}
        base, median = names.index("no_change"), names.index("median_3")
        for at, name in enumerate(names):
            skill, over_median = 1 - mean[at] / mean[base], 1 - mean[at] / mean[median]
            skills = limits(1 - drawn[:, at] / drawn[:, base])
            more = mean[2 * k + at] - mean[2 * k + base]
            entry = {
                "error": mean[at],
                "error_95": limits(drawn[:, at]),
                "median_error": quantile(size[:, at], weight, 0.5),
                "bias": mean[3 * k + at],
                "bias_95": limits(drawn[:, 3 * k + at]),
                "mean_overestimate": mean[k + at],
                "too_high": mean[2 * k + at],
                "too_high_95": limits(drawn[:, 2 * k + at]),
                "skill": skill,
                "skill_95": skills,
                "skill_over_median_3": over_median,
                "skill_over_median_3_95": limits(1 - drawn[:, at] / drawn[:, median]),
            }
            if name in ("blend", "trees") and "mean_pace" in names:
                other = names.index("mean_pace")
                entry["skill_over_mean_pace"] = 1 - mean[at] / mean[other]
                entry["skill_over_mean_pace_95"] = limits(1 - drawn[:, at] / drawn[:, other])
            if name in CANDIDATES:
                entry["label"] = label(skill, *skills, more)
            if spread is not None:
                covered = mean[4 * k + at]
                entry["covered"] = covered
                entry["covered_95"] = limits(drawn[:, 4 * k + at])
                entry["interval"] = [100 * float(np.expm1(item)) for item in spread[horizon][name]]
                entry["accurate"] = bool(COVERED[0] <= covered <= COVERED[1])
            models[name] = entry
        result[str(horizon)] = {"people": people, "forecasts": int(here.sum()), "models": models}
    return result


def ratios(
    person: np.ndarray, above: np.ndarray, below: np.ndarray, samples: int = SAMPLES
) -> tuple[np.ndarray, np.ndarray]:
    """Sum of ``above`` over sum of ``below`` for each column, and its bootstrap samples."""
    above, below = above.reshape(len(person), -1), below.reshape(len(person), -1)
    k = above.shape[1]
    sums = by_person(person, np.column_stack([above, below]))
    total, draws = sums.sum(0), resampled(sums, samples)
    with np.errstate(invalid="ignore", divide="ignore"):
        return total[:k] / total[k:], draws[:, :k] / draws[:, k:]


def against(
    pairs: Pairs, forecasts: dict[str, np.ndarray], mask: np.ndarray, name: str = "last_pace"
) -> dict:
    """One model against both references of AST in one group, for each horizon."""
    result = {}
    for horizon in HORIZONS:
        here = mask & (pairs.horizon == horizon)
        person = pairs.person[here]
        people = len(np.unique(person))
        if people < SMALLEST_CELL:
            continue
        weight = equal_people(person, pairs.horizon[here])
        actual = pairs.actual[here]
        order = (name, "no_change", "median_3")
        error = np.column_stack([percent(forecasts[item][here], actual) for item in order])
        columns = np.column_stack([np.abs(error), 100.0 * (error > TOO_HIGH)]) * weight[:, None]
        expected = pairs.line["slope"][here] * pairs.delta[here]
        change = actual - pairs.y[here, 0]
        columns = np.column_stack(
            [columns, weight, weight * change * expected, weight * expected**2]
        )
        sums = by_person(person, columns)
        total, draws = sums.sum(0), resampled(sums)
        skill, over = 1 - total[0] / total[1], 1 - total[0] / total[2]
        skills, overs = limits(1 - draws[:, 0] / draws[:, 1]), limits(1 - draws[:, 0] / draws[:, 2])
        more = (total[3] - total[4]) / total[6]
        result[str(horizon)] = {
            "people": people,
            "forecasts": int(here.sum()),
            "error": total[0] / total[6],
            "error_no_change": total[1] / total[6],
            "skill": skill,
            "skill_95": skills,
            "skill_over_median_3": over,
            "skill_over_median_3_95": overs,
            "more_too_high": more,
            "continues": total[7] / total[8],
            "continues_95": limits(draws[:, 7] / draws[:, 8]),
            "passes": bool(
                people >= 300
                and min(skill, over) >= BETTER
                and min(skills[0], overs[0]) > 0
                and more <= MORE_OVERESTIMATES
            ),
        }
    return result
