"""A lighter workout from an ordinary one (DECISIONS 105).

The owner switches a lighter week on. The rules first make the ordinary workout, and only then does
this module lower it: the same exercises with fewer sets and lighter loads. The shares are a
heuristic. No study gives the best ones, and AST never says when such a week would help.
"""

from dataclasses import dataclass, replace
from decimal import Decimal

from ast_app.analytics.loads import (
    LoadChoice,
    LoadScale,
    easier,
    is_harder,
    load_scale,
    min_step,
)
from ast_app.analytics.model import DEFAULT_PROGRESSION_CONFIG, ProgressionConfig
from ast_app.analytics.observations import (
    BODY_MASS_CONVENTIONS,
    NO_BODY_MASS,
    BodyMassSeries,
    lifted_load,
    recorded_load,
)
from ast_app.analytics.progression import Recommendation, WarmUp, typical_sets, warm_ups_for
from ast_app.planning.candidates import Candidate
from ast_app.planning.regions import half_up

# At least this many repetitions in reserve. The lighter load leaves more in most cases.
LIGHTER_RIR = Decimal(4)


@dataclass(frozen=True, slots=True, kw_only=True)
class LighterShares:
    """What is left of the ordinary load and number of sets, in percent."""

    load_percent: int
    sets_percent: int


@dataclass(frozen=True, slots=True, kw_only=True)
class LighterTarget:
    """An exercise as it is trained in a lighter week, beside its ordinary target."""

    ordinary: Candidate
    candidate: Candidate
    warm_ups: tuple[WarmUp, ...] = ()


def lighter_sets(sets: int, shares: LighterShares) -> int:
    """At least one set less, and at least one."""
    return max(1, min(sets - 1, half_up(sets * shares.sets_percent / 100)))


def lighter_load(
    candidate: Candidate,
    shares: LighterShares,
    *,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    progression: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
) -> LoadChoice:
    """The share of the lifted load, rounded to an available one, at least one step lighter."""
    load, found = candidate.load_kg, candidate.recommendation
    if load is None:
        return LoadChoice(None)
    convention = candidate.key.loading_convention
    scale = found.scale if found is not None else None
    if scale is None:
        # The start load of a plan, for an exercise that was never logged.
        scale = _first_scale(candidate, progression)
    step = min_step(scale.equipment_type, load, progression)
    share = Decimal(shares.load_percent) / 100
    last = found.last_session if found is not None else None
    if convention not in BODY_MASS_CONVENTIONS:
        wanted = load * share
    elif last is None or (measured := body_mass.on(last.performed_on)) is None:
        # Without a body mass there is no share of what is lifted, so one step it is.
        wanted = load
    else:
        mass = measured.body_mass_kg
        wanted = recorded_load(convention, lifted_load(convention, load, mass) * share, mass)
    return easier(scale, load, wanted, step)


def read_as_lighter(
    load: Decimal | None,
    sets: int,
    found: Recommendation | None,
    progression: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
) -> tuple[Decimal | None, int]:
    """The load and sets, so that a workout done as they say is read as a lighter one.

    With the usual number of sets, a load above the last ordinary one makes an ordinary workout
    (``set_lighter_aside``). Where the rules work the load out again, for example after sets of 15
    for a range of 6 to 8, 90% of it can still be above the last one. The sets then stay below the
    usual number. With a single usual set there is none to take away, so the last load stays.
    """
    last = found.last_session if found is not None else None
    if load is None or found is None or found.scale is None or last is None:
        return load, sets
    if last.working_load is None or not is_harder(found.scale, load, last.working_load):
        return load, sets
    usual = typical_sets(found.sessions, progression)
    if usual == 1:
        return last.working_load, sets
    return load, min(sets, usual - 1)


def _first_scale(candidate: Candidate, progression: ProgressionConfig) -> LoadScale:
    return load_scale(
        convention=candidate.key.loading_convention,
        exercise_type=candidate.exercise.equipment_type,
        device=None,
        history_kg=(),
        config=progression,
    )


def lighter_target(
    ordinary: Candidate,
    shares: LighterShares,
    *,
    body_mass: BodyMassSeries = NO_BODY_MASS,
    progression: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG,
) -> LighterTarget:
    choice = lighter_load(ordinary, shares, body_mass=body_mass, progression=progression)
    # Where no lighter load exists, fewer sets and repetitions are all that is left.
    lowered = choice.load_kg is not None
    reps = ordinary.target_reps
    found = ordinary.recommendation
    load, sets = read_as_lighter(
        choice.load_kg if lowered else ordinary.load_kg,
        lighter_sets(ordinary.sets, shares),
        found,
        progression,
    )
    target = found.target if found is not None else None
    return LighterTarget(
        ordinary=ordinary,
        candidate=replace(
            ordinary,
            sets=sets,
            load_kg=load,
            target_reps=reps if lowered or reps is None else ordinary.rep_low,
            target_rir=max(ordinary.target_rir, LIGHTER_RIR),
        ),
        # Only where the ordinary target has warm-ups: a careful start has none.
        warm_ups=warm_ups_for(
            load,
            convention=ordinary.key.loading_convention,
            equipment_type=found.scale.equipment_type,
            mechanics=ordinary.exercise.mechanics,
            config=progression,
        )
        if found is not None
        and found.scale is not None
        and target is not None
        and target.warm_ups
        and target.load_kg == ordinary.load_kg
        else (),
    )
