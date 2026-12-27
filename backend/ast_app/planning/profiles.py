"""Training profiles: versioned sets of starting values (V0.5b, plan V0.5 section 9, DECISIONS 089).

A profile holds only what differs from the rules of AST. Hybrid holds nothing, so it gives the same
results as before the profiles existed. The values are heuristics with a direction, not a measured
need of a person; their sources are in docs/SOURCES.md. Change ``version`` whenever a value changes:
saved results name the rules that made them.
"""

from dataclasses import dataclass, replace
from decimal import Decimal
from functools import lru_cache

from ast_app.analytics import DEFAULT_PROGRESSION_CONFIG, ProgressionConfig
from ast_app.analytics.model import HARD_ABDOMINALS, MANY_REPETITIONS
from ast_app.domain import ProfileName
from ast_app.planning.config import DEFAULT_PLAN_CONFIG, PlanConfig, starter_id

# Barbell lifts that have a range of their own in the rules of AST too.
HEAVY_LIFTS = (
    "barbell-bench-press",
    "barbell-back-squat",
    "barbell-deadlift",
    "barbell-sumo-deadlift",
)
# Compound exercises whose load can rise in small steps: a barbell, dumbbells or added weight. Left
# out on purpose, so no profile asks for a heavier one: the press behind the neck, the upright row,
# and the goblet squat, which the arms limit before the legs.
FREE_WEIGHT_COMPOUNDS = (
    "barbell-front-squat",
    "barbell-bent-over-row",
    "barbell-lunge",
    "close-grip-bench-press",
    "incline-barbell-bench-press",
    "t-bar-row",
    "weighted-dip",
    "dumbbell-lunge",
    "dumbbell-romanian-deadlift",
    "barbell-hip-thrust",
    "barbell-overhead-press",
    "barbell-romanian-deadlift",
    "trap-bar-deadlift",
    "weighted-pull-up",
    "dumbbell-arnold-press",
    "dumbbell-bulgarian-split-squat",
    "dumbbell-seal-row",
    "flat-dumbbell-bench-press",
    "incline-dumbbell-press",
    "seated-dumbbell-shoulder-press",
    "single-arm-dumbbell-row",
)
# Exercises of one joint with a load, and the face pull, which is as light.
LIGHT_EXERCISES = (
    "barbell-curl",
    "barbell-shrug",
    "barbell-wrist-curl",
    "ez-bar-preacher-curl",
    "ez-bar-reverse-curl",
    "ez-bar-skull-crusher",
    "cable-chest-fly",
    "cable-crunch",
    "cable-glute-kickback",
    "cable-hammer-curl",
    "cable-hip-abduction",
    "cable-hip-adduction",
    "cable-lateral-raise",
    "cable-overhead-triceps-extension",
    "cable-rear-delt-fly",
    "straight-arm-cable-pulldown",
    "dumbbell-chest-fly",
    "dumbbell-front-raise",
    "dumbbell-rear-delt-fly",
    "dumbbell-triceps-kickback",
    "dumbbell-wrist-curl",
    "incline-dumbbell-curl",
    "leg-press-calf-raise",
    "lying-leg-curl",
    "machine-back-extension",
    "machine-crunch",
    "machine-hip-abduction",
    "machine-hip-adduction",
    "machine-lateral-raise",
    "machine-seated-calf-raise",
    "machine-torso-rotation",
    "smith-machine-shrug",
    "ez-bar-curl",
    "ez-bar-french-press",
    "cable-biceps-curl",
    "cable-cross-body-triceps-extension",
    "cable-face-pull",
    "cable-triceps-pushdown",
    "cable-woodchop",
    "single-arm-cable-triceps-pushdown",
    "dumbbell-biceps-curl",
    "dumbbell-hammer-curl",
    "dumbbell-lateral-raise",
    "dumbbell-overhead-triceps-extension",
    "dumbbell-preacher-curl",
    "dumbbell-shrug",
    "dumbbell-side-bend",
    "dumbbell-standing-calf-raise",
    "leg-extension",
    "machine-chest-fly",
    "machine-preacher-curl",
    "machine-standing-calf-raise",
    "machine-triceps-extension",
    "reverse-pec-deck",
    "seated-leg-curl",
)
# With another range a load is often worked out again from the estimated 1RM. A profile with ranges of
# its own lets it rise by this share at a time, or by one step, so a change of the profile gives no
# sudden jump. Hybrid keeps the rule from before the profiles, without a limit.
MAX_RISE = Decimal("0.05")
# Abdominals with body weight progress only by repetitions (DECISIONS 069), in every profile.
BODYWEIGHT_ABDOMINALS = ("captains-chair-leg-raise", "hanging-knee-raise")
# Exercises whose range comes from what they are, not from the aim of the training.
IN_EVERY_PROFILE = (
    (BODYWEIGHT_ABDOMINALS, 12, 20),
    (MANY_REPETITIONS, 12, 20),
    (HARD_ABDOMINALS, 8, 15),
)


@dataclass(frozen=True, slots=True, kw_only=True)
class TrainingProfile:
    """What a profile changes. None leaves the value to the installation and the rules of AST."""

    name: ProfileName
    version: str
    region_weights: tuple[tuple[str, float], ...] | None = None
    # The range of every exercise without one below, and the exercises with one.
    rep_range: tuple[int, int] | None = None
    exercise_rep_ranges: tuple[tuple[str, int, int], ...] | None = None
    # Sets per exercise of a proposed workout, instead of those of the last workouts.
    sets: int | None = None
    # Weighted sets per week: moderate from, high above. Always both.
    map_limits: tuple[Decimal, Decimal] | None = None

    def __post_init__(self) -> None:
        if (self.rep_range is None) != (self.exercise_rep_ranges is None):
            raise ValueError("A profile sets all repetition ranges or none.")
        if self.sets is not None and self.sets < 1:
            raise ValueError("A profile needs at least one set.")
        if self.map_limits is not None and not 0 < self.map_limits[0] <= self.map_limits[1]:
            raise ValueError("Map limits must satisfy 0 < moderate from <= high above.")


def _ranges(*groups: tuple[tuple[str, ...], int, int]) -> tuple[tuple[str, int, int], ...]:
    return tuple((starter_id(slug), low, high) for slugs, low, high in groups for slug in slugs)


PROFILES: dict[ProfileName, TrainingProfile] = {
    profile.name: profile
    for profile in (
        TrainingProfile(name=ProfileName.HYBRID, version="hybrid-v1"),
        TrainingProfile(
            name=ProfileName.STRENGTH,
            version="strength-v2",
            # The regions that the squat, the hinge, the presses and the rows train directly, then
            # those that help in them.
            region_weights=(
                ("chest", 1.0),
                ("shoulders", 1.0),
                ("biceps", 0.5),
                ("triceps", 0.5),
                ("forearms", 0.25),
                ("abdominals", 0.5),
                ("lats", 1.0),
                ("upper_back", 1.0),
                ("traps_neck", 0.25),
                ("lower_back", 0.5),
                ("glutes", 1.0),
                ("quadriceps", 1.0),
                ("hamstrings", 1.0),
                ("adductors", 0.25),
                ("calves", 0.5),
            ),
            rep_range=(8, 10),
            exercise_rep_ranges=_ranges(
                (HEAVY_LIFTS, 3, 6),
                (FREE_WEIGHT_COMPOUNDS, 5, 8),
                *IN_EVERY_PROFILE,
            ),
            sets=4,
            map_limits=(Decimal(5), Decimal(10)),
        ),
        TrainingProfile(
            name=ProfileName.HYPERTROPHY,
            version="hypertrophy-v2",
            # Every region is a goal of its own, so the small ones count half instead of a quarter.
            region_weights=(
                ("chest", 1.0),
                ("shoulders", 1.0),
                ("biceps", 1.0),
                ("triceps", 1.0),
                ("forearms", 0.5),
                ("abdominals", 1.0),
                ("lats", 1.0),
                ("upper_back", 1.0),
                ("traps_neck", 0.5),
                ("lower_back", 0.5),
                ("glutes", 1.0),
                ("quadriceps", 1.0),
                ("hamstrings", 1.0),
                ("adductors", 0.5),
                ("calves", 1.0),
            ),
            rep_range=(8, 12),
            exercise_rep_ranges=_ranges(
                (HEAVY_LIFTS, 6, 10),
                (LIGHT_EXERCISES, 10, 15),
                *IN_EVERY_PROFILE,
            ),
            sets=4,
            map_limits=(Decimal(12), Decimal(20)),
        ),
        # The load keeps strength and size, so only the amount goes down.
        TrainingProfile(
            name=ProfileName.MAINTENANCE,
            version="maintenance-v1",
            sets=2,
            map_limits=(Decimal(3), Decimal(9)),
        ),
    )
}


@lru_cache
def plan_rules(name: ProfileName, base: PlanConfig = DEFAULT_PLAN_CONFIG) -> PlanConfig:
    """The planning rules of a profile: ``base`` itself when the profile changes none of them."""
    profile = PROFILES[name]
    if profile.region_weights is None:
        return base
    return replace(
        base, version=f"{base.version}-{profile.version}", region_weights=profile.region_weights
    )


@lru_cache
def progression_rules(
    name: ProfileName, base: ProgressionConfig = DEFAULT_PROGRESSION_CONFIG
) -> ProgressionConfig:
    """The rules of the targets in a profile: ``base`` itself when it changes no range."""
    profile = PROFILES[name]
    if profile.rep_range is None or profile.exercise_rep_ranges is None:
        return base
    return replace(
        base,
        version=f"{base.version}-{profile.version}",
        default_rep_range=profile.rep_range,
        exercise_rep_ranges=profile.exercise_rep_ranges,
        recalibration_max_rise=MAX_RISE,
    )
