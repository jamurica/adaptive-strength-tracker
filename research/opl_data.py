"""OpenPowerlifting data for the study in ``opl_study.py``: read, clean, count and split.

The download and everything made from it stay in the Git-ignored ``.ast-local/openpowerlifting``.
A person is only a number here; no name leaves this module.
"""

import hashlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import polars as pl

YEAR = 365.25
FIRST_DAY = "2012-01-01"  # before it, hardly any meet had a class without equipment
CUTOFF = "2023-01-01"  # training ends before it, the test begins on it
FOLLOW_UP = 487  # days: the end of the window around 12 months
LAST_ORIGIN = "2025-06-30"  # every origin of the test can be followed for the whole time
MINIMUM_AGE = 14
TEST_SHARE = 3  # of 10 parts of the people
SPLIT_SALT = "ast-openpowerlifting-2026"
LIFTS = ("squat", "bench", "deadlift")

COLUMNS = {
    "Name": pl.String,
    "Sex": pl.String,
    "Event": pl.String,
    "Equipment": pl.String,
    "Age": pl.Float64,
    "BodyweightKg": pl.Float64,
    "Squat1Kg": pl.Float64,
    "Squat2Kg": pl.Float64,
    "Squat3Kg": pl.Float64,
    "Best3SquatKg": pl.Float64,
    "Bench1Kg": pl.Float64,
    "Bench2Kg": pl.Float64,
    "Bench3Kg": pl.Float64,
    "Best3BenchKg": pl.Float64,
    "Deadlift1Kg": pl.Float64,
    "Deadlift2Kg": pl.Float64,
    "Deadlift3Kg": pl.Float64,
    "Best3DeadliftKg": pl.Float64,
    "TotalKg": pl.Float64,
    "Place": pl.String,
    "Dots": pl.Float64,
    "Tested": pl.String,
    "Date": pl.String,
    "MeetCountry": pl.String,
    "Sanctioned": pl.String,
}
ATTEMPTS = [f"{lift}{number}Kg" for lift in ("Squat", "Bench", "Deadlift") for number in (1, 2, 3)]


def day(text: str) -> int:
    """Days since 1970-01-01."""
    return int(np.datetime64(text, "D").astype(int))


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def tenth(name: str) -> int:
    """The part (0 to 9) of a person. ``X``, ``X #1`` and ``X #2`` always stay together."""
    return _hash(name, 0) % 10


def fifth(name: str) -> int:
    """The fold (0 to 4) of a person, independent of the part. Fold 0 is the validation."""
    return _hash(name, 8) % 5


def _hash(name: str, at: int) -> int:
    base = name.split(" #")[0].strip().casefold()
    return int.from_bytes(hashlib.sha256(f"{SPLIT_SALT}|{base}".encode()).digest()[at : at + 8])


@dataclass(frozen=True)
class Step:
    name: str
    people: int
    results: int


def read_rows(csv: Path) -> pl.DataFrame:
    """The needed columns of every row, with the date as days and the birth date as an interval."""
    rows = pl.read_csv(csv, columns=list(COLUMNS), schema_overrides=COLUMNS)
    year = pl.col("Date").str.slice(0, 4).cast(pl.Int32)
    exact = pl.col("Age") == pl.col("Age").floor()
    return rows.with_columns(
        t=pl.col("Date").str.to_date("%Y-%m-%d").to_physical(),
    ).with_columns(
        # An exact age A: born in the year that ends A years before the meet. An age of A.5: the
        # person turns A + 1 in the calendar year of the meet.
        born_from=pl.when(exact)
        .then(1970 + pl.col("t") / YEAR - pl.col("Age") - 1)
        .otherwise(year - pl.col("Age") - 0.5),
        born_to=pl.when(exact)
        .then(1970 + pl.col("t") / YEAR - pl.col("Age"))
        .otherwise(year - pl.col("Age") + 0.5),
    )


def people(rows: pl.DataFrame) -> pl.DataFrame:
    """One line for each name: first entry of any kind and the signs of a shared name."""
    seen = rows.filter(pl.col("Place") != "NS")
    abroad = (
        seen.group_by("Name", "t")
        .agg(pl.col("MeetCountry").n_unique().alias("countries"))
        .group_by("Name")
        .agg((pl.col("countries").max() > 1).alias("two_countries"))
    )
    found = (
        seen.group_by("Name")
        .agg(
            first=pl.col("t").min(),
            sexes=pl.col("Sex").n_unique(),
            ages=pl.col("Age").count(),
            gap=pl.col("born_from").max() - pl.col("born_to").min(),
        )
        .join(abroad, on="Name")
        .sort("Name")
    )
    names = found["Name"].to_list()
    return found.with_columns(
        person=pl.int_range(pl.len()),
        tenth=pl.Series([tenth(name) for name in names], dtype=pl.Int64),
        fifth=pl.Series([fifth(name) for name in names], dtype=pl.Int64),
        numbered=pl.col("Name").str.contains(" #", literal=True),
        # Two ages that differ by more than a year of birth belong to two people.
        conflict=(pl.col("sexes") > 1) | (pl.col("gap").fill_null(0) > 1) | pl.col("two_countries"),
    )


def cohort(
    rows: pl.DataFrame, known: pl.DataFrame, equipment: str = "Raw", conflicts: bool = False
) -> tuple[pl.DataFrame, list[Step]]:
    """The results that enter the study, one for each person and day, and what each step removes.

    ``conflicts`` keeps the people whose entries look like two people, for an alternative choice.
    """
    steps: list[Step] = []

    def keep(name: str, table: pl.DataFrame) -> pl.DataFrame:
        steps.append(Step(name, table["Name"].n_unique(), table.height))
        return table

    table = keep("All entries of the file", rows)
    table = keep("Women and men (Mx: too few for a group)", table.filter(pl.col("Sex") != "Mx"))
    table = keep(
        f"Full meets ({equipment}; squat, bench press and deadlift; sanctioned)",
        table.filter(
            (pl.col("Event") == "SBD")
            & (pl.col("Equipment") == equipment)
            & (pl.col("Sanctioned") == "Yes")
        ),
    )
    table = keep(f"Since {FIRST_DAY[:4]}", table.filter(pl.col("t") >= day(FIRST_DAY)))
    entries = table
    table = keep(
        "With a total, all three lifts and a body weight; not disqualified",
        table.filter(
            pl.col("Place").str.contains(r"^\d+$|^G$")
            & (pl.col("TotalKg") > 0)
            & (pl.col("Best3SquatKg") > 0)
            & (pl.col("Best3BenchKg") > 0)
            & (pl.col("Best3DeadliftKg") > 0)
            & (pl.col("BodyweightKg") > 0)
            & (pl.col("Dots") > 0)
        ),
    )
    table = keep(
        "One result for each day (the best total)",
        table.sort(["Name", "t", "TotalKg", "Dots"], descending=[False, False, True, True]).unique(
            ["Name", "t"], keep="first", maintain_order=True
        ),
    )
    table = table.join(
        known.select("Name", "person", "tenth", "fifth", "first", "ages", "numbered", "conflict"),
        on="Name",
    )
    table = keep("Age known at least once", table.filter(pl.col("ages") > 0))
    table = keep(
        "No sign of a shared name (sex, year of birth, two countries on one day)",
        table.filter(~pl.col("conflict") | conflicts),
    )
    # The age at a meet comes from this meet and earlier ones only.
    table = (
        table.sort("person", "t")
        .with_columns(
            low=pl.col("born_from").cum_max().over("person"),
            high=pl.col("born_to").cum_min().over("person"),
        )
        .with_columns(
            low=pl.col("low").forward_fill().over("person"),
            high=pl.col("high").forward_fill().over("person"),
        )
        .with_columns(age=1970 + pl.col("t") / YEAR - (pl.col("low") + pl.col("high")) / 2)
    )
    table = keep(
        f"Aged {MINIMUM_AGE} or more, or unknown on that day",
        table.filter(pl.col("age").is_null() | (pl.col("age") >= MINIMUM_AGE)),
    )
    failed = (
        entries.filter(pl.col("Place") == "DQ")
        .select("Name", failed_t=pl.col("t"))
        .unique()
        .sort("failed_t")
    )
    made = pl.sum_horizontal([(pl.col(name) > 0).cast(pl.Int32) for name in ATTEMPTS])
    results = (
        table.sort("t")
        .with_columns(after=pl.col("t") + 1)
        .join_asof(
            failed,
            left_on="after",
            right_on="failed_t",
            by="Name",
            strategy="forward",
            check_sortedness=False,
        )
        .sort("person", "t")
        .select(
            "person",
            "tenth",
            "fifth",
            "t",
            "numbered",
            "age",
            "failed_t",
            female=pl.col("Sex") == "F",
            total=pl.col("TotalKg"),
            squat=pl.col("Best3SquatKg"),
            bench=pl.col("Best3BenchKg"),
            deadlift=pl.col("Best3DeadliftKg"),
            dots=pl.col("Dots"),
            weight=pl.col("BodyweightKg"),
            experience=(pl.col("t") - pl.col("first")) / YEAR,
            tested=pl.col("Tested").is_not_null(),
            made=pl.when(pl.all_horizontal([pl.col(name).is_not_null() for name in ATTEMPTS]))
            .then(made)
            .otherwise(None),
        )
    )
    return results, steps


def split(results: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """The working part (its people, before the cutoff) and the test part (all other people)."""
    test = pl.col("tenth") < TEST_SHARE
    return (
        results.filter(~test & (pl.col("t") < day(CUTOFF))),
        results.filter(test),
    )
