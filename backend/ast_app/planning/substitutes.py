"""Alternatives for a proposed exercise that is not available or not wanted (S3).

A substitute trains similar muscles and fits the limits next to the other exercises. It keeps its
own V0.3 target, or has no load; nothing is transferred from the exercise it replaces.
"""

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from ast_app.analytics.volume import MuscleShare
from ast_app.planning.candidates import Candidate, Source
from ast_app.planning.config import PlanConfig
from ast_app.planning.selection import EPSILON, Problem


@dataclass(frozen=True, slots=True, kw_only=True)
class Substitute:
    candidate: Candidate
    # Cosine similarity of the muscle weights, 0 to 1.
    similarity: float
    same_pattern: bool
    other_equipment: bool


def muscle_similarity(first: Candidate, second: Candidate) -> float:
    """Cosine of the two exercises' muscle weights."""
    return share_similarity(first.exercise.muscles, second.exercise.muscles)


def share_similarity(first: Iterable[MuscleShare], second: Iterable[MuscleShare]) -> float:
    """Cosine of two sets of muscle weights, 0 without any."""
    return cosine(muscle_weights(first), muscle_weights(second))


def muscle_weights(shares: Iterable[MuscleShare]) -> dict[str, float]:
    return {share.muscle: float(share.weight) for share in shares}


def cosine(one: Mapping[str, float], two: Mapping[str, float]) -> float:
    common = one.keys() & two.keys()
    if not common:
        return 0.0
    # A fixed order of muscles, so the order of the assignments cannot change the sum.
    dot = sum(one[muscle] * two[muscle] for muscle in sorted(common))
    norms = math.sqrt(sum(one[m] ** 2 for m in sorted(one)) * sum(two[m] ** 2 for m in sorted(two)))
    return dot / norms if norms else 0.0


def find_substitutes(
    problem: Problem, chosen: Sequence[int], index: int, config: PlanConfig
) -> tuple[Substitute, ...]:
    """Up to ``max_substitutes`` for one chosen exercise, best first.

    Of equally good ones, those on equipment that neither the exercise nor a better substitute uses
    come first: a taken machine is the usual reason to swap.
    """
    item = problem.candidates[index]
    rest = [other for other in chosen if other != index]
    own = muscle_weights(item.exercise.muscles)
    ranked: list[tuple[float, int, Substitute]] = []
    for other, candidate in enumerate(problem.candidates):
        if other in chosen or not problem.fits(rest, other):
            continue
        # The place of the skeleton stays filled.
        if problem.open_places([*rest, other]):
            continue
        similarity = cosine(own, muscle_weights(candidate.exercise.muscles))
        if similarity < config.min_similarity - EPSILON:
            continue
        pattern = item.exercise.movement_pattern
        same_pattern = pattern is not None and candidate.exercise.movement_pattern == pattern
        score = similarity + config.substitute_term_share * problem.terms[other]
        score += config.pattern_bonus if same_pattern else 0.0
        score -= config.outside_penalty if candidate.source == Source.OUTSIDE else 0.0
        found = Substitute(
            candidate=candidate,
            similarity=similarity,
            same_pattern=same_pattern,
            other_equipment=candidate.exercise.equipment_type != item.exercise.equipment_type,
        )
        ranked.append((round(score, 9), other, found))
    ranked.sort(key=lambda entry: (-entry[0], entry[1]))
    best: list[Substitute] = []
    used = {item.exercise.equipment_type}
    while len(best) < min(config.max_substitutes, len(ranked)):
        left = [entry for entry in ranked if entry[2] not in best]
        equal = [entry[2] for entry in left if entry[0] == left[0][0]]
        found = next(
            (entry for entry in equal if entry.candidate.exercise.equipment_type not in used),
            equal[0],
        )
        best.append(found)
        used.add(found.candidate.exercise.equipment_type)
    # One alternative uses other equipment, also when it is less similar.
    if best and not any(entry.other_equipment for entry in best):
        other_type = next((entry[2] for entry in ranked if entry[2].other_equipment), None)
        if other_type is not None:
            best[-1 if len(best) == config.max_substitutes else len(best) :] = [other_type]
    return tuple(best)
