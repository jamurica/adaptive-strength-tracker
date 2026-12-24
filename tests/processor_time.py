"""A speed limit that a busy or slower computer does not break.

Wall-clock time grows while other programs use the processor. These tests therefore compare the
processor time of the work with that of a fixed calculation of the same kind (decimals, sorting and
small objects), measured in turns. A busy computer slows both, so the ratio stays; slower code
changes only the work.
"""

import gc
import statistics
import time
from collections.abc import Callable
from decimal import Decimal

ROUNDS = 3


def _reference() -> Decimal:
    """About a third of a second on the computer that the limits were measured on."""
    total = Decimal(0)
    for number in range(900):
        rows = [
            {"load": Decimal(number % 7 + index) / 4, "day": (index * 37) % 101}
            for index in range(200)
        ]
        rows.sort(key=lambda row: (row["day"], row["load"]))
        total += sum((row["load"] * (1 + Decimal(row["day"]) / 30) for row in rows), Decimal(0))
        total += Decimal(str(statistics.fmean(float(row["load"]) for row in rows)))
    return total


def _seconds(work: Callable[[], object]) -> float:
    gc.collect()
    started = time.process_time()
    work()
    return time.process_time() - started


def relative_cost(work: Callable[[], object], rounds: int = ROUNDS) -> float:
    """Processor time of ``work`` in all threads, as a multiple of the reference calculation.

    The smallest of the measured times counts on both sides, so one interruption changes nothing.
    """
    pairs = [(_seconds(_reference), _seconds(work)) for _ in range(rounds)]
    return min(item[1] for item in pairs) / min(item[0] for item in pairs)
