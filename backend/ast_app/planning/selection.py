"""Choose the exercises of one workout: greedy, then swaps of single exercises (decision 4).

The value of a workout is a sum over regions with falling returns, plus terms per exercise. The
greedy choice explains itself, and the exact optimum of the same problem is computed only in tests
and in the replay (``research/planning_replay.py``).
"""

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from ast_app.domain import Mechanics
from ast_app.planning.candidates import Candidate
from ast_app.planning.config import PlanConfig
from ast_app.planning.regions import RegionState

# Differences below this are ties, so rounding cannot decide between equal choices.
EPSILON = 1e-9


def compound_starts(candidates: Iterable[Candidate]) -> frozenset[str]:
    """Untrained regions that at least one of the compound candidates could start."""
    return frozenset(
        slug
        for item in candidates
        if item.exercise.mechanics == Mechanics.COMPOUND
        for slug in item.starts
    )


def exercise_term(
    candidate: Candidate,
    config: PlanConfig,
    *,
    as_of: date,
    by_compound: Collection[str] = (),
    previous: Collection[str] = (),
    rejections: Mapping[str, date] | None = None,
) -> float:
    """The preference terms of an exercise per set (plan section 3.6)."""
    term = 0.0
    if candidate.in_history:
        regular = min(1.0, candidate.recent_workouts / config.regular_workouts)
        term = config.history_bonus + config.regular_bonus * regular
    if candidate.exercise_id in previous:
        term += config.continuity_bonus
    isolation = candidate.exercise.mechanics == Mechanics.ISOLATION
    if isolation and any(slug in by_compound for slug in candidate.starts):
        term -= config.start_isolation_penalty
    rejected = (rejections or {}).get(candidate.exercise_id)
    if rejected is not None:
        age = max(0, (as_of - rejected).days)
        term -= config.rejection_penalty * max(0.0, 1 - age / config.rejection_days)
    return term


@dataclass(frozen=True, slots=True)
class Problem:
    """Candidates in a stable order, their terms per set and the regions' states."""

    candidates: tuple[Candidate, ...]
    terms: tuple[float, ...]
    states: Mapping[str, RegionState]
    exercises: int
    # Every exercise is valued with the usual number of sets. Otherwise a careful start with fewer
    # sets would make an untrained region less likely to be chosen, because it is untrained.
    usual_sets: int
    max_region_sets: float

    def region_sets(self, chosen: Collection[int], sets: int | None = None) -> dict[str, float]:
        """Credited sets per region, with the planned sets or the same number for every exercise."""
        totals: dict[str, float] = {}
        for index in sorted(chosen):
            candidate = self.candidates[index]
            for slug, credit in candidate.credits:
                totals[slug] = totals.get(slug, 0.0) + credit * (sets or candidate.sets)
        return totals

    def value(self, chosen: Collection[int]) -> float:
        totals = self.region_sets(chosen, self.usual_sets)
        regions = sum(
            self.states[slug].value(totals[slug]) for slug in self.states if slug in totals
        )
        return regions + self.usual_sets * sum(self.terms[index] for index in sorted(chosen))

    def fits(self, chosen: Collection[int], added: int) -> bool:
        """Whether one more exercise keeps every limit of the workout."""
        new = self.candidates[added]
        if added in chosen:
            return False
        others = [self.candidates[index] for index in chosen]
        pattern = new.exercise.movement_pattern
        if any(
            item.main_region == new.main_region
            or (pattern is not None and item.exercise.movement_pattern == pattern)
            for item in others
        ):
            return False
        if sum(item.area.slug == new.area.slug for item in others) >= new.area.max_exercises:
            return False
        totals = self.region_sets(chosen)
        return all(
            totals.get(slug, 0.0) + credit * new.sets <= self.max_region_sets + EPSILON
            for slug, credit in new.credits
        )


def _add_best(problem: Problem, chosen: list[int]) -> bool:
    if len(chosen) >= problem.exercises:
        return False
    best: tuple[float, int] | None = None
    for index in range(len(problem.candidates)):
        if problem.fits(chosen, index):
            value = problem.value([*chosen, index])
            if best is None or value > best[0] + EPSILON:
                best = value, index
    if best is None:
        return False
    chosen.append(best[1])
    return True


def _best_swap(problem: Problem, chosen: Sequence[int]) -> list[int] | None:
    current = problem.value(chosen)
    best: tuple[float, list[int]] | None = None
    for position in range(len(chosen)):
        rest = [*chosen[:position], *chosen[position + 1 :]]
        for index in range(len(problem.candidates)):
            if index == chosen[position] or not problem.fits(rest, index):
                continue
            trial = [*chosen[:position], index, *chosen[position + 1 :]]
            value = problem.value(trial)
            if value > current + EPSILON and (best is None or value > best[0] + EPSILON):
                best = value, trial
    return best[1] if best is not None else None


def select(problem: Problem) -> tuple[int, ...]:
    """Indices of the chosen candidates, in the order they were chosen."""
    chosen: list[int] = []
    while _add_best(problem, chosen):
        pass
    # Each swap raises the value, so this ends. A swap can also make room for one more exercise.
    while (swapped := _best_swap(problem, chosen)) is not None:
        chosen = swapped
        while _add_best(problem, chosen):
            pass
    return tuple(chosen)
