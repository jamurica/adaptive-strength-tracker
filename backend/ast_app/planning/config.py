"""Versioned parameters of the next workout proposal, ``ast-plan-v2`` (plan V0.5, section 3).

The region weights and limits are heuristics for spreading training over the body, not physiology.
Change ``version`` whenever a value changes, so a stored proposal can be traced to its rules.
"""

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, fields, is_dataclass
from uuid import NAMESPACE_URL, uuid5

from ast_app.analytics.model import BODY_REGIONS, BodyRegion


def starter_id(slug: str) -> str:
    """The catalog ID of a starter exercise, derived from its slug as in ``ast_app.seed``."""
    return str(uuid5(NAMESPACE_URL, f"urn:ast:exercise:{slug}"))


# Exercises that can be proposed without history, where the owner has no compound one (decision 5). The conventional
# deadlift is left out: it is primary for three regions and secondary for three more, so it would
# win nearly every workout. The Romanian deadlift and the hip thrust cover the same regions, and
# the deadlift stays a candidate for owners who log it, and a substitute for everyone.
BASIC_EXERCISES = (
    "barbell-bench-press",
    "barbell-overhead-press",
    "barbell-bent-over-row",
    "barbell-back-squat",
    "barbell-romanian-deadlift",
    "barbell-hip-thrust",
    "flat-dumbbell-bench-press",
    "incline-dumbbell-press",
    "seated-dumbbell-shoulder-press",
    "single-arm-dumbbell-row",
    "dumbbell-bulgarian-split-squat",
    "dumbbell-lateral-raise",
    "dumbbell-biceps-curl",
    "dumbbell-overhead-triceps-extension",
    "push-up",
    "pull-up",
    "hanging-knee-raise",
    # The only basic exercise for the calves, which no compound exercise trains directly.
    "dumbbell-standing-calf-raise",
)

# The regions of the map that share the training of the week. The obliques have no share (DECISIONS
# 087): one would take from every other region. The map shows them all the same.
WITHOUT_SHARE = ("obliques",)
PLAN_REGIONS = tuple(region for region in BODY_REGIONS if region.slug not in WITHOUT_SHARE)

# Lower weights for regions trained mostly indirectly (decision 3).
HYBRID_WEIGHTS = (
    ("chest", 1.0),
    ("shoulders", 1.0),
    ("biceps", 1.0),
    ("triceps", 1.0),
    ("forearms", 0.25),
    ("abdominals", 1.0),
    ("lats", 1.0),
    ("upper_back", 1.0),
    ("traps_neck", 0.25),
    ("lower_back", 0.25),
    ("glutes", 1.0),
    ("quadriceps", 1.0),
    ("hamstrings", 1.0),
    ("adductors", 0.25),
    ("calves", 1.0),
)


@dataclass(frozen=True, slots=True)
class Area:
    """Regions that share a limit of exercises per workout."""

    slug: str
    regions: tuple[str, ...]
    max_exercises: int
    # Any primary muscle in the area counts, not only the exercise's main region.
    any_primary: bool = False


AREAS = (
    Area(
        "legs_glutes",
        ("glutes", "quadriceps", "hamstrings", "adductors", "calves"),
        2,
        any_primary=True,
    ),
    Area("chest", ("chest",), 1),
    Area("back", ("lats", "upper_back", "traps_neck", "lower_back"), 1),
    Area("shoulders", ("shoulders",), 1),
    Area("biceps_forearms", ("biceps", "forearms"), 1),
    Area("triceps", ("triceps",), 1),
    Area("core", ("abdominals",), 1),
)


@dataclass(frozen=True, slots=True)
class Place:
    """One place of the workout skeleton. Without regions, any exercise can take it."""

    slug: str
    regions: tuple[str, ...] = ()
    # Only the region trained directly the longest ago counts, so the regions take turns.
    rotates: bool = False


FREE = "free"
# Calves and adductors belong to the area, so they share its limit, but they do not fill the place
# (DECISIONS 072): a calf raise alone is no leg training. They compete for a free place.
_LEGS = Place("legs_glutes", ("glutes", "quadriceps", "hamstrings"))
_ARMS = Place("arms_shoulders", ("biceps", "triceps", "shoulders"), rotates=True)
# The user's skeleton (DECISIONS 069, 072), in order of priority: a workout of n exercises uses the first
# n places, and further exercises are free. A shrug alone is no back exercise.
SKELETON = (
    _LEGS,
    Place("chest", ("chest",)),
    Place("back", ("lats", "upper_back")),
    _ARMS,
    Place(FREE),
    _ARMS,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class PlanConfig:
    version: str = "ast-plan-v2"
    regions: tuple[BodyRegion, ...] = PLAN_REGIONS
    region_weights: tuple[tuple[str, float], ...] = HYBRID_WEIGHTS
    # Muscles that give no credit to their map region: hip flexors belong to the quadriceps region
    # on the map, but a leg raise does not train the quadriceps.
    uncredited_muscles: tuple[str, ...] = ("hip_flexors",)

    # Size of a workout: medians of the last N workouts, or defaults with fewer than the minimum.
    typical_workouts: int = 8
    min_typical_workouts: int = 3
    default_exercises: int = 5
    default_sets: int = 3
    default_sessions_per_week: float = 2.5
    # A longer gap counts as this many days in the frequency, so a break does not lower it further.
    frequency_gap_cap: int = 7
    # Region credits that an average set gives, for the weekly targets.
    credits_per_set: float = 2.0

    # Exposure: this share from the long window, the rest from the short one.
    long_days: int = 28
    short_days: int = 7
    long_share: float = 0.5
    # How fast the value of a set falls with exposure: e^(-falloff) at the target.
    falloff: float = 2.0

    # Candidates.
    history_days: int = 365
    basic_exercises: tuple[str, ...] = tuple(starter_id(slug) for slug in BASIC_EXERCISES)
    discomfort_from: int = 2
    discomfort_days: int = 14
    # Fewest days between two workouts that train the same main region directly.
    min_days_between: int = 2

    # Limits per workout.
    areas: tuple[Area, ...] = AREAS
    max_region_sets: float = 8.0
    # What a workout must contain, as far as the candidates allow.
    skeleton: tuple[Place, ...] = SKELETON
    # The same exercise in at most this many of so many consecutive workouts, when another one
    # trains its main region.
    variety_max: int = 2
    variety_window: int = 3

    # A region without a counted set for more than this many days starts again (decision 11).
    untrained_days: int = 28
    start_sets: int = 2
    start_rir: int = 3

    # Terms per set. The unit is one set for an untrained region of weight 1.
    # An exercise of the owner's history, and up to as much again for one trained regularly: in this
    # many workouts of the last days.
    history_bonus: float = 0.10
    regular_bonus: float = 0.10
    regular_workouts: int = 4
    regular_days: int = 56
    continuity_bonus: float = 0.05
    # Only when a compound candidate could start the same region.
    start_isolation_penalty: float = 0.30
    rejection_penalty: float = 0.50
    rejection_days: int = 28

    # Substitutes.
    max_substitutes: int = 2
    min_similarity: float = 0.5
    pattern_bonus: float = 0.10
    # The preference terms count this much, so similar muscles decide first.
    substitute_term_share: float = 0.4
    outside_penalty: float = 0.15

    # Reuse of a saved proposal: break threshold max(days, factor x median gap), as in V0.3.
    break_days: int = 28
    break_factor: float = 2.0

    def __post_init__(self) -> None:
        slugs = [region.slug for region in self.regions]
        if sorted(slug for slug, _ in self.region_weights) != sorted(slugs):
            raise ValueError("Every region needs exactly one weight.")
        if any(weight < 0 for _, weight in self.region_weights) or not self.total_weight > 0:
            raise ValueError("Region weights cannot be negative or all 0.")
        in_areas = [slug for area in self.areas for slug in area.regions]
        if sorted(in_areas) != sorted(slugs):
            raise ValueError("Every region belongs to exactly one area.")
        if any(area.max_exercises < 0 for area in self.areas):
            raise ValueError("An area limit cannot be negative.")
        if any(slug not in slugs for place in self.skeleton for slug in place.regions):
            raise ValueError("The skeleton can only use known regions.")
        if not 1 <= self.variety_max <= self.variety_window:
            raise ValueError("Variety must satisfy 1 <= maximum <= window.")
        counts = (
            self.typical_workouts,
            self.min_typical_workouts,
            self.default_exercises,
            self.default_sets,
            self.frequency_gap_cap,
            self.history_days,
            self.regular_workouts,
            self.regular_days,
            self.start_sets,
            self.untrained_days,
            self.rejection_days,
            self.break_days,
        )
        if min(counts) < 1:
            raise ValueError("Counts and day limits must be positive.")
        if not 0 < self.short_days < self.long_days or not 0 <= self.long_share <= 1:
            raise ValueError("Windows must satisfy 0 < short < long and a share from 0 to 1.")
        if (
            min(
                self.default_sessions_per_week,
                self.credits_per_set,
                self.max_region_sets,
                self.falloff,
            )
            <= 0
        ):
            raise ValueError("Rates and caps must be positive.")
        if not 0 < self.min_similarity <= 1 or self.max_substitutes < 0:
            raise ValueError("Substitutes need a similarity between 0 and 1.")

    @property
    def total_weight(self) -> float:
        return sum(weight for _, weight in self.region_weights)

    def payload(self) -> dict[str, object]:
        """Every parameter as plain JSON values, in a stable order, for storage and hashing."""
        return {item.name: _plain(getattr(self, item.name)) for item in fields(self)}

    def payload_hash(self) -> str:
        text = json.dumps(self.payload(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _plain(value: object) -> object:
    if is_dataclass(value) and not isinstance(value, type):
        return {item.name: _plain(getattr(value, item.name)) for item in fields(value)}
    if isinstance(value, Mapping):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_plain(item) for item in value]
    return value


DEFAULT_PLAN_CONFIG = PlanConfig()
