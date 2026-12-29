"""The targets of V0.3 worked out again from docs/METHODOLOGY.md, for ``year_simulation.py``.

This is a second implementation on purpose. It uses nothing of ``ast_app``, so an error in the rules
of the program does not hide itself. It reads "V0.3 adaptive progression", "Available loads" and
"A lighter week by hand". What it does not work out is ``UNKNOWN`` and is not compared: the loads of
added weight and assistance, whose share counts with the body mass. With added weight every step of
these artificial people is a small one, so a step that waits is worked out for the other loads only.
"""

import math
import statistics
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date

UNKNOWN = "unknown to the referee"
SMALL = 1e-6


@dataclass(frozen=True)
class Session:
    day: date
    identity: str
    rows: Sequence[Mapping]
    discomfort: int | None = None
    lighter: bool = False


def same(first: object, second: object) -> bool:
    if isinstance(first, (int, float)) and isinstance(second, (int, float)):
        return abs(first - second) < 0.006
    return first == second


@dataclass(frozen=True)
class Loads:
    """The loads that exist, from the table "Available loads"."""

    kind: str
    increment: float | None = None
    recorded: tuple[float, ...] = field(default=())

    def with_history(self, sessions: Sequence[Session]) -> "Loads":
        found = {row["weight_kg"] for item in sessions for row in item.rows}
        return Loads(self.kind, self.increment, tuple(sorted(found - {None})))

    def grid(self, most: float) -> list[float]:
        if self.increment:
            found = [n * self.increment for n in range(int(most / self.increment) + 3)]
        elif self.kind == "dumbbell":
            found = [*range(1, 11), *range(12, 51, 2)]
        elif self.kind == "kettlebell":
            found = [*range(4, 17, 2), *range(20, 49, 4)]
        else:
            found = [n * 2.5 for n in range(int(most / 2.5) + 3)]
        return sorted({*map(float, found), *self.recorded})

    def has(self, load: float) -> bool:
        return any(same(load, item) for item in self.grid(load + 10))

    def step(self, load: float) -> float:
        if self.kind == "barbell":
            return 2.5
        if self.kind == "dumbbell":
            return 1 if load <= 10 else 2
        return 2

    def at_most(self, load: float, convention: str = "total") -> float:
        """A load that exists, not above the wanted one; for the first load of a person."""
        least = 20.0 if self.kind == "barbell" else 0.0
        found = [item for item in self.grid(load + 10) if item <= load + SMALL]
        if convention in ("added", "assistance"):
            return found[-1] if found else 0.0
        positive = [item for item in found if item >= max(least, 1)]
        return positive[-1] if positive else next(i for i in self.grid(60) if i >= max(least, 1))

    def harder(self, load: float) -> float | None:
        wanted = load + self.step(load) - SMALL
        return next((item for item in self.grid(load + 60) if item >= wanted), None)

    def cut(self, load: float, wanted: float) -> float | None:
        most = min(wanted, load - self.step(load)) + SMALL
        found = [item for item in self.grid(load) if 0 < item <= most]
        return found[-1] if found else None


def judged(session: Session) -> list[Mapping]:
    """The working sets at the working load."""
    load = working_load(session)
    return [row for row in session.rows if row["weight_kg"] == load]


def working_load(session: Session) -> float | None:
    counts = Counter(row["weight_kg"] for row in session.rows if row["weight_kg"] is not None)
    if not counts:
        return None
    return max(counts, key=lambda load: (counts[load], load))


def reps(session: Session) -> list[int]:
    return [row["repetitions"] for row in judged(session)]


def usual_sets(sessions: Sequence[Session]) -> int:
    counts = [len(judged(item)) for item in sessions[:3]]
    most = max(counts.count(value) for value in counts)
    return next(value for value in counts if counts.count(value) == most)


def ordinary_sessions(sessions: Sequence[Session]) -> list[Session]:
    """Newest first, without the sessions of lighter weeks that are set aside."""
    read: list[Session] = []
    for item in reversed(sessions):
        if item.lighter and read and not heavier(item, read):
            continue
        read.insert(0, item)
    return read


def heavier(item: Session, read: Sequence[Session]) -> bool:
    if len(judged(item)) < usual_sets(read):
        return False
    now, then = working_load(item), working_load(read[0])
    if now == then:
        return min(reps(item)) > min(reps(read[0]))
    return now is not None and then is not None and now > then


@dataclass(frozen=True)
class Saved:
    """The range of a saved target, and the sessions that were known then."""

    day: date
    bounds: tuple[int, int]
    known: frozenset[str]


def range_then(saved: Sequence[Saved], session: Session) -> tuple[int, int] | None:
    """The range of the last target saved before a session, else of the first one after it."""
    before = [
        item for item in saved if item.day <= session.day and session.identity not in item.known
    ]
    return (before[-1] if before else saved[0]).bounds if saved else None


def e1rm(load: float, count: int) -> float | None:
    if not 1 <= count <= 15:
        return None
    return load * factor(count)


def factor(count: float) -> float:
    if count == 1:
        return 1.0
    return ((1 + count / 30) + 36 / (37 - count)) / 2


def end_of_wait(load: float, following: float, low: int) -> int | None:
    """In how many repetitions of every set a far step comes. None: the step is no far one."""
    if (following - load) * 3 < load - SMALL:
        return None
    enough = following * factor(low) - SMALL
    return next((count for count in range(1, 20) if load * factor(count) >= enough), 20)


def wait_of(load: float | None, low: int, loads: Loads, convention: str) -> int | None:
    """The same for the next load. A load that is not known as a whole never waits."""
    following = loads.harder(load) if load is not None else None
    if following is None or convention not in ("total", "per_hand"):
        return None
    return end_of_wait(load, following, low)


def careful(row: Mapping) -> bool:
    """A recorded reserve of one or less, or failure."""
    if row.get("muscular_failure"):
        return True
    return row.get("rir") is not None and row["rir"] <= 1


def decide(
    sessions: Sequence[Session],
    today: date,
    low: int,
    high: int,
    *,
    loads: Loads,
    convention: str,
    max_rise: float | None = None,
    saved: Sequence[Saved] = (),
    trained: Sequence[Session] = (),
    round_days: int = 0,
) -> tuple | None:
    """Action, load, repetitions and sets by the table "Rules". None: not for this referee.

    ``trained`` holds every session of the exercise when ``sessions`` are those of one line of a plan.
    ``round_days`` is how often one round of the plan has the exercise.
    """
    if convention == "assistance":
        return None
    read = ordinary_sessions(sessions)
    # Lighter sessions after the last ordinary one divide the time without the exercise.
    since = [item for item in sessions if item.lighter and item.day > read[0].day]
    if any(item.lighter and item.day == read[0].day and item not in read for item in sessions):
        return None
    if len(read) < 2:
        return "insufficient_data", None, None, None
    last = read[0]
    done, load, sets = reps(last), working_load(last), usual_sets(read)
    weigh = convention != "added"

    days = sorted({item.day for item in sessions if item not in since and item.day < today})
    gaps = [(b - a).days for a, b in zip(days, days[1:], strict=False)][-3:]
    rhythm = statistics.median(gaps) if len(gaps) >= 2 else 7
    # Days of another line divide the time as well: they make no break and hide none.
    # After as many ordinary days of them as one round has, at least three, a time off is over.
    marks = sorted({last.day, today, *(s.day for s in (*since, *trained) if s.day > last.day)})
    back = {s.day for s in trained if not s.lighter and s.day > last.day}
    pairs = zip(marks, marks[1:], strict=False)
    without = max(
        ((b - a).days for a, b in pairs if sum(d >= b for d in back) < max(3, round_days)),
        default=0,
    )

    hurt = [item.discomfort or 0 for item in (last, *since[:1])]
    if max(hurt) >= 2:
        return "hold_discomfort", load, max(min(done), 1), len(done)

    then = range_then(saved, last)
    changed = then not in (None, (low, high)) and not all(low <= count <= high for count in done)
    median = statistics.median(done)
    far_above, far_below = median >= high + 2, median <= low - 3

    def estimated() -> float | None:
        found = [e1rm(load, count) for count in done if e1rm(load, count) is not None]
        return statistics.median(found) / factor(low + 2) if found else None

    if without > max(28, 2 * rhythm):
        if load is None:
            return "recalibrate_break", None, low, sets
        base = load
        if far_below and weigh:
            found = estimated()
            base = min(load, found) if found is not None else load
        value = (loads.cut(load, base * 0.9) or load) if weigh else UNKNOWN
        return "recalibrate_break", value, low, sets

    action, value, aim, count = usual_rule(
        read, load, low, high, sets, loads, convention, estimated, changed, far_above, far_below,
        max_rise, trained,
    )  # fmt: skip

    def held(aim: int) -> int:
        """Before a very large step a held load keeps the repetitions of the last session."""
        wait = wait_of(load, low, loads, convention) if min(done) >= high else None
        return aim if wait is None else max(aim, min(min(done), wait))

    if without > max(14, 1.5 * rhythm):
        if action == "increase_load":
            return "hold_after_gap", load, held(high), count
        if action == "increase_reps":
            # At the top of the range the repetitions wait for the next load. Not after a gap.
            return "hold_after_gap", load, held(high) if min(done) >= high else aim, count
        if action == "recalibrate" and value is not UNKNOWN and value > load:
            if far_above or min(done) >= low:
                aim = held(max(aim, min(high, min(done) + 1)))
            return action, load, aim, count
    return action, value, aim, count


def usual_rule(
    read, load, low, high, sets, loads, convention, estimated, changed, far_above, far_below,
    max_rise, trained,
) -> tuple:  # fmt: skip
    last, before = read[0], read[1]
    weigh = convention != "added"
    both = not (last.lighter or before.lighter)
    if both and not any(row["repetitions"] for item in (last, before) for row in item.rows):
        # Two sessions of nothing but zeros: one step less, whatever the last ranges were (v6).
        fewer = min(sets, len(reps(last)))
        if load is None:
            return "hold_decline", None, low, fewer
        value = loads.cut(load, load)
        if value is None:
            lighter = [item for item in loads.grid(load) if 0 < item < load - SMALL]
            value = lighter[-1] if lighter else None
        if value is None and not weigh:
            return UNKNOWN, UNKNOWN, low, fewer
        if value is None:
            return "hold_decline", load, low, fewer
        return "decrease_load", value, low, fewer
    if load is not None:
        earlier = statistics.median(reps(before)) <= low - 3
        if changed or far_above or (far_below and earlier and both):
            if not weigh:
                return UNKNOWN, UNKNOWN, UNKNOWN, UNKNOWN
            wanted = estimated()
            above = far_above or min(reps(last)) >= low
            if above:
                # What the same sets would give without anything above the top of the range.
                top = double_progression(
                    read, load, low, high, sets, loads, convention, both, trained
                )
            if wanted is None:
                return top if above else ("insufficient_data", None, None, None)
            found = [item for item in loads.grid(wanted + 10) if 0 < item <= wanted + SMALL]
            if not found:
                return "recalibrate", UNKNOWN, low, sets
            value = found[-1]
            if max_rise is not None and value > load:
                most = [item for item in found if item <= load * (1 + max_rise) + SMALL]
                limit = most[-1] if most and most[-1] > load else loads.harder(load)
                value = min(value, limit) if limit is not None else value
            if above and (top[1], top[2]) > (value, low):
                return top
            return "recalibrate", value, low, sets
    return double_progression(read, load, low, high, sets, loads, convention, both, trained)


def double_progression(
    read, load, low, high, sets, loads, convention, both, trained
) -> tuple:  # fmt: skip
    """Rules 5 to 8: from the repetitions of the last two sessions."""
    last, before, weigh = read[0], read[1], convention != "added"
    done, same_load = reps(last), load == working_load(before)
    if all(count >= high for count in done):
        following = loads.harder(load) if load is not None else None
        wait = wait_of(load, low, loads, convention)
        if wait is not None and min(done) < wait:
            return "increase_reps", load, min(done) + 1, sets
        cautious = all(careful(row) for row in judged(last))
        again = same_load and all(count >= high for count in reps(before))
        if wait is not None:
            # The page said when a very large step comes, also with other loads in between.
            others = [item for item in trained if item.identity != last.identity]
            at_load = [
                i for i in (*read[1:], *others) if working_load(i) == load and i.day <= last.day
            ]
            again = again or bool(at_load) and min(reps(max(at_load, key=lambda i: i.day))) >= high
        if cautious and not again:
            return "hold_effort", load, min(min(done), wait) if wait is not None else high, sets
        if load is None:
            return "top_no_load", None, high, sets
        if following is None:
            return "top_no_load", load, high, sets
        return "increase_load", following, low, sets

    def below(session: Session) -> bool:
        found = reps(session)
        return sum(count < low for count in found) * 2 >= len(found)

    if below(last) and below(before) and same_load and both:
        fewer = min(sets, len(done))
        if load is None:
            return "hold_decline", None, low, fewer
        if not weigh:
            return UNKNOWN, UNKNOWN, low, fewer
        value = loads.cut(load, load * 0.95)
        if value is None:
            return "hold_decline", load, low, fewer
        return "decrease_load", value, low, fewer
    if below(last):
        return "hold_single_weaker", load, low, sets
    return "increase_reps", load, max(low, min(high, math.floor(min(done)) + 1)), sets
