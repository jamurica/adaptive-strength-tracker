"""Forecast origins of the OpenPowerlifting study: what is known at a meet, and what came next."""

from dataclasses import dataclass

import numpy as np
import opl_data as data
import polars as pl

LAGS = 8  # at most the last 8 results of the window
WINDOW = 730  # days
MINIMUM_RESULTS = 3
MINIMUM_SPAN = 180  # days
# Around 3, 6 and 12 months: from two thirds to four thirds of each.
HORIZONS = {3: (61, 121), 6: (122, 243), 12: (244, 487)}


@dataclass(frozen=True)
class Table:
    """The results of one part as arrays, sorted by person and day."""

    person: np.ndarray
    t: np.ndarray
    start: np.ndarray  # index of the first result of the person
    columns: dict[str, np.ndarray]

    @classmethod
    def of(cls, results: pl.DataFrame) -> "Table":
        results = results.sort("person", "t")
        person = results["person"].to_numpy()
        first = np.r_[True, person[1:] != person[:-1]] if len(person) else np.zeros(0, bool)
        start = np.maximum.accumulate(np.where(first, np.arange(len(person)), 0))
        columns = {
            name: results[name].to_numpy()
            for name in results.columns
            if name not in ("person", "t")
        }
        return cls(person, results["t"].to_numpy().astype(np.int64), start, columns)

    def __len__(self) -> int:
        return len(self.person)


@dataclass(frozen=True)
class History:
    """For each result the last ones up to it: column 0 is the result itself, 1 the one before."""

    index: np.ndarray  # (n, LAGS), only valid where ``inside``
    inside: np.ndarray
    ago: np.ndarray  # years before the origin, 0 where not inside
    count: np.ndarray
    span: np.ndarray  # days


def history(table: Table, window: int = WINDOW) -> History:
    index = np.arange(len(table))[:, None] - np.arange(LAGS)[None, :]
    inside = index >= table.start[:, None]
    index = np.where(inside, index, 0)
    days = table.t[:, None] - table.t[index]
    inside &= days <= window
    days = np.where(inside, days, 0)
    return History(index, inside, days / data.YEAR, inside.sum(1), days.max(1))


def eligible(found: History) -> np.ndarray:
    return (found.count >= MINIMUM_RESULTS) & (found.span >= MINIMUM_SPAN)


def next_result(table: Table) -> np.ndarray:
    """The index of the next result of the same person, or -1."""
    follow = np.arange(1, len(table) + 1)
    same = np.r_[table.person[1:] == table.person[:-1], False]
    return np.where(same, follow, -1)


def first_in_window(table: Table, horizon: int) -> np.ndarray:
    """The first result inside the window of a horizon, whatever lies between, or -1."""
    low, high = HORIZONS[horizon]
    found = np.full(len(table), -1)
    current = next_result(table)
    for _ in range(40):
        open_ = (current >= 0) & (found < 0)
        if not open_.any():
            break
        rows = np.flatnonzero(open_)
        gap = table.t[current[rows]] - table.t[rows]
        hit = (gap >= low) & (gap <= high)
        found[rows[hit]] = current[rows[hit]]
        step = next_result(table)[current[rows]]
        current[rows] = np.where(gap > high, -1, step)
    return found
