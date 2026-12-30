"""Question 1 of the OpenPowerlifting study: the pace of change within the same person."""

import numpy as np
import opl_data as data
from opl_measures import SMALLEST_CELL, by_person, limits, ratios, resampled
from opl_models import AGES, EXPERIENCE, bands, level_bands, level_cuts
from opl_origins import Table, next_result

GAP = (61, 730)  # days
NAMES = {
    "experience": ["under 1 year", "1-2", "2-3", "3-5", "5-8", "8 and more"],
    "age": ["14-17", "18-23", "24-34", "35-44", "45-54", "55 and more"],
    "sex": ["men", "women"],
    "level": ["lowest third", "middle third", "highest third"],
}


def yearly(slope: np.ndarray | float) -> np.ndarray | float:
    """A slope of ln a year as percent a year."""
    return 100 * np.expm1(slope)


def intervals(table: Table, first: int, last: int) -> dict[str, np.ndarray]:
    """Two results of one person that follow each other, with the bands at the start."""
    following = next_result(table)
    gap = np.where(following >= 0, table.t[following] - table.t, -1)
    start = np.flatnonzero(
        (gap >= GAP[0]) & (gap <= GAP[1]) & (table.t >= first) & (table.t <= last)
    )
    end = following[start]
    columns = table.columns
    female = columns["female"][start].astype(bool)
    before = np.where(start > table.start[start], start - 1, -1)
    dots = columns["dots"]
    has = before >= 0
    earlier = np.full(len(start), -1)
    level = dots[before[has]]
    earlier[has] = level_bands(level, female[has], level_cuts(level, female[has]))
    # The wrong way, on the same intervals: the level from the result that the change starts from.
    same = np.full(len(start), -1)
    level = dots[start[has]]
    same[has] = level_bands(level, female[has], level_cuts(level, female[has]))
    return {
        "start": start,
        "end": end,
        "person": table.person[start],
        "years": gap[start] / data.YEAR,
        "experience": bands(columns["experience"][start], EXPERIENCE),
        "age": bands(columns["age"][start], AGES),
        "sex": female.astype(int),
        "level": earlier,
        "level_wrong": same,
    }


def pace(person, change, years, band, count, names) -> list[dict]:
    """The slope through zero in each band, with its uncertainty over people."""
    inside = band[:, None] == np.arange(count)[None, :]
    above, below = (change * years)[:, None] * inside, (years**2)[:, None] * inside
    slope, draws = ratios(person, above, below)
    found = []
    for at in range(count):
        here = inside[:, at]
        people = len(np.unique(person[here]))
        if people < SMALLEST_CELL:
            continue
        found.append(
            {
                "band": names[at],
                "people": people,
                "intervals": int(here.sum()),
                "pace": yearly(slope[at]),
                "pace_95": [yearly(item) for item in limits(draws[:, at])],
            }
        )
    return found


def together(found: dict, change: np.ndarray) -> dict[str, list[dict]]:
    """All four factors at once: the pace of each band with the others at their average."""
    known = np.flatnonzero(np.all([found[name] >= 0 for name in NAMES], axis=0))
    person, years = found["person"][known], found["years"][known]
    blocks, places = [np.ones((len(known), 1))], {}
    at = 1
    for name, labels in NAMES.items():
        band = found[name][known]
        places[name] = {0: None} | {value: at + value - 1 for value in range(1, len(labels))}
        blocks.append((band[:, None] == np.arange(1, len(labels))[None, :]).astype(float))
        at += len(labels) - 1
    design = np.hstack(blocks)
    timed = design * years[:, None]
    k = design.shape[1]
    squares = (timed[:, :, None] * timed[:, None, :]).reshape(len(known), -1)
    sums = by_person(person, np.hstack([squares, timed * change[known][:, None]]))
    average = np.average(design, axis=0, weights=years)

    def solve(total: np.ndarray) -> np.ndarray:
        return np.linalg.lstsq(total[: k * k].reshape(k, k), total[k * k :], rcond=None)[0]

    effects = np.stack([solve(sums.sum(0)), *(solve(row) for row in resampled(sums))])
    result = {}
    for name, labels in NAMES.items():
        own = [place for place in places[name].values() if place is not None]
        rest = average.copy()
        rest[own] = 0
        values = effects @ rest
        result[name] = []
        for value, text in enumerate(labels):
            band_people = len(np.unique(person[found[name][known] == value]))
            if band_people < SMALLEST_CELL:
                continue
            place = places[name][value]
            paces = yearly(values + (0 if place is None else effects[:, place]))
            result[name].append(
                {
                    "band": text,
                    "people": band_people,
                    "pace": float(paces[0]),
                    "pace_95": limits(paces[1:]),
                }
            )
    return result


def same_people(table: Table, years: int = 4) -> dict:
    """People with a result near each of their first yearly dates, against the first result."""
    experience, value = table.columns["experience"], np.log(table.columns["total"])
    nearest = np.rint(experience).astype(int)
    away = np.abs(experience - nearest)
    use = (nearest <= years) & ((nearest > 0) | (experience < 0.25))
    order = np.lexsort((away, nearest, table.person))
    order = order[use[order]]
    key = table.person[order].astype(np.int64) * 10 + nearest[order]
    _, first = np.unique(key, return_index=True)
    rows = order[first]
    persons, inverse = np.unique(table.person[rows], return_inverse=True)
    grid = np.full((len(persons), years + 1), np.nan)
    grid[inverse, nearest[rows]] = value[rows]
    result = {}
    for stay in (1, 2, 4):
        full = ~np.isnan(grid[:, : stay + 1]).any(1)
        change = grid[full, : stay + 1] - grid[full, :1]
        if full.sum() < SMALLEST_CELL:
            continue
        draws = resampled(np.column_stack([change, np.ones(len(change))]))
        result[str(stay)] = {
            "people": int(full.sum()),
            "above_first": [float(yearly(item)) for item in change.mean(0)],
            "above_first_95": [
                [float(yearly(item)) for item in limits(draws[:, at] / draws[:, -1])]
                for at in range(stay + 1)
            ],
        }
    return result


def question_1(table: Table, first: int, last: int, panel: Table | None = None) -> dict:
    found = intervals(table, first, last)
    person, years = found["person"], found["years"]
    start, end = found["start"], found["end"]
    everyone = np.zeros(len(person), int)
    result: dict = {
        "people": len(np.unique(person)),
        "intervals": len(person),
        "median_months": 12 * float(np.median(years)),
        "overall": {},
        "alone": {},
        "together": {},
    }
    for name in ("total", *data.LIFTS, "dots", "weight"):
        values = np.log(table.columns[name])
        [result["overall"][name]] = pace(
            person, values[end] - values[start], years, everyone, 1, ["all"]
        )
    values = np.log(table.columns["total"])
    change = values[end] - values[start]
    for name, labels in NAMES.items():
        result["alone"][name] = pace(person, change, years, found[name], len(labels), labels)
    labels = NAMES["level"]
    result["alone"]["level_wrong"] = pace(person, change, years, found["level_wrong"], 3, labels)
    result["together"] = together(found, change)
    # The same with one vote for each person, and the middle change of intervals of half a year on.
    _, inverse, counts = np.unique(person, return_inverse=True, return_counts=True)
    vote = 1 / counts[inverse]
    slope, draws = ratios(person, change * years * vote, years**2 * vote)
    result["each_person_once"] = {
        "pace": yearly(slope[0]),
        "pace_95": [yearly(item) for item in limits(draws[:, 0])],
    }
    long = years >= 0.5
    result["median_pace_from_half_a_year"] = float(yearly(np.median(change[long] / years[long])))
    result["share_lower_result"] = 100 * float((change < 0).mean())
    result["same_people"] = same_people(panel or table)
    return result
