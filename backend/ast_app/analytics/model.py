"""Versioned parameters for strength estimation, training analytics, the muscle map and progression.

Change ``version`` whenever a parameter or formula changes, so stored or exported results can be
traced to the rules that produced them.
"""

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from uuid import NAMESPACE_URL, uuid5

from ast_app.domain import MuscleView


class Confidence(StrEnum):
    NORMAL = "normal"
    LOW = "low"


@dataclass(frozen=True, slots=True, kw_only=True)
class ModelConfig:
    version: str = "ast-strength-v1"
    formulas: tuple[str, ...] = ("epley", "brzycki")
    ensemble: str = "mean"
    # Effective repetitions up to this value give normal-confidence estimates.
    normal_max_effective_reps: Decimal = Decimal(10)
    # Above the normal range and up to this value, estimates are low confidence. Beyond it, none.
    low_confidence_max_effective_reps: Decimal = Decimal(15)
    # Body-mass matching: latest measurement on or before the training date, at most this old.
    body_mass_max_age_days: int = 30

    def __post_init__(self) -> None:
        if (
            not Decimal(1)
            <= self.normal_max_effective_reps
            <= self.low_confidence_max_effective_reps
        ):
            raise ValueError("Effective repetition limits must satisfy 1 <= normal <= low.")
        # Brzycki divides by 37 - n, which must stay positive.
        if self.low_confidence_max_effective_reps >= 37:
            raise ValueError("Effective repetitions must stay below 37 for Brzycki.")
        if self.body_mass_max_age_days < 0:
            raise ValueError("The body-mass age limit cannot be negative.")


DEFAULT_MODEL = ModelConfig()


@dataclass(frozen=True, slots=True, kw_only=True)
class TrainingAnalyticsConfig:
    """Versioned rules for session bests, muscle volume and period comparison.

    Strength estimates inside these views still follow ``ModelConfig``. Change ``version`` when a
    counting rule or limit here changes.
    """

    # v2 (DECISIONS 040): the session threshold applies only to bests; totals always compare.
    version: str = "ast-training-v2"
    # A difference between the highest session bests of two periods is reported only when each
    # period has at least this many sessions with that best. Otherwise it is "insufficient data".
    # Counts, sums and per-week rates have no threshold.
    min_sessions_for_bests: int = 2
    min_period_days: int = 7
    max_period_days: int = 366
    # Weekly muscle volume covers at most this many Monday-start weeks.
    max_weeks: int = 52
    # Dashboard overview: the last N days against the N days before them, the muscles with the
    # most weighted sets, and the most recently trained comparison keys within a look-back.
    overview_days: int = 28
    overview_top_muscles: int = 5
    overview_recent_groups: int = 3
    overview_recent_days: int = 365

    def __post_init__(self) -> None:
        if self.min_sessions_for_bests < 1:
            raise ValueError("Comparing bests needs at least one session per period.")
        if not 1 <= self.min_period_days <= self.max_period_days:
            raise ValueError("Period limits must satisfy 1 <= minimum <= maximum.")
        if self.max_weeks < 1:
            raise ValueError("Weekly volume needs at least one week.")
        if not self.min_period_days <= self.overview_days <= self.max_period_days:
            raise ValueError("The overview period must respect the period limits.")
        if min(self.overview_top_muscles, self.overview_recent_groups) < 0:
            raise ValueError("Overview list lengths cannot be negative.")
        if self.overview_recent_days < 1:
            raise ValueError("The overview look-back needs at least one day.")


DEFAULT_TRAINING_CONFIG = TrainingAnalyticsConfig()


@dataclass(frozen=True, slots=True, kw_only=True)
class BodyRegion:
    """A part of the muscle map: one or more vocabulary muscles, drawn on one or both views."""

    slug: str
    muscles: tuple[str, ...]
    views: tuple[MuscleView, ...]


FRONT, BACK = MuscleView.FRONT, MuscleView.BACK

# The only mapping of muscles to regions. Every vocabulary muscle belongs to exactly one region.
BODY_REGIONS = (
    BodyRegion(slug="chest", muscles=("pectorals",), views=(FRONT,)),
    BodyRegion(
        slug="shoulders",
        muscles=("anterior_deltoids", "lateral_deltoids", "posterior_deltoids", "rotator_cuff"),
        views=(FRONT, BACK),
    ),
    BodyRegion(slug="biceps", muscles=("biceps",), views=(FRONT,)),
    BodyRegion(slug="triceps", muscles=("triceps",), views=(BACK,)),
    BodyRegion(slug="forearms", muscles=("forearms",), views=(FRONT, BACK)),
    BodyRegion(slug="abdominals", muscles=("abdominals",), views=(FRONT,)),
    BodyRegion(slug="obliques", muscles=("obliques",), views=(FRONT,)),
    BodyRegion(slug="lats", muscles=("lats",), views=(BACK,)),
    BodyRegion(slug="upper_back", muscles=("upper_back",), views=(BACK,)),
    BodyRegion(slug="traps_neck", muscles=("trapezius", "neck"), views=(FRONT, BACK)),
    BodyRegion(slug="lower_back", muscles=("spinal_erectors",), views=(BACK,)),
    BodyRegion(slug="glutes", muscles=("glutes", "abductors"), views=(BACK,)),
    BodyRegion(slug="quadriceps", muscles=("quadriceps", "hip_flexors"), views=(FRONT,)),
    BodyRegion(slug="hamstrings", muscles=("hamstrings",), views=(BACK,)),
    BodyRegion(slug="adductors", muscles=("adductors",), views=(FRONT,)),
    BodyRegion(slug="calves", muscles=("calves",), views=(BACK,)),
)


# Responses show weighted sets per week to this step, and a map level follows the value as shown.
MAP_VALUE_STEP = Decimal("0.01")


@dataclass(frozen=True, slots=True, kw_only=True)
class MuscleMapConfig:
    """Versioned regions, color thresholds and effort limit of the muscle map.

    The thresholds are weighted sets per week: none at 0, low below ``moderate_from``, moderate up to
    and including ``high_above``, high beyond it. They are compared with the value rounded to
    ``MAP_VALUE_STEP``, as it is shown, so they have at most two decimal places. They can be
    overridden in the settings, so every response repeats the values used. Change ``version`` when a
    default or the mapping changes.
    """

    version: str = "ast-muscle-map-v2"
    regions: tuple[BodyRegion, ...] = BODY_REGIONS
    moderate_from: Decimal = Decimal(10)
    high_above: Decimal = Decimal(20)
    # Sets are split into RIR at most this value, above it and not recorded. No effect on levels.
    effort_rir_limit: Decimal = Decimal(4)

    def __post_init__(self) -> None:
        if not 0 < self.moderate_from <= self.high_above:
            raise ValueError("Map thresholds must satisfy 0 < moderate_from <= high_above.")
        if any(value != value.quantize(MAP_VALUE_STEP) for value in self.thresholds):
            raise ValueError("Map thresholds can have at most two decimal places.")
        slugs = [region.slug for region in self.regions]
        if len(set(slugs)) != len(slugs):
            raise ValueError("Each map region must appear once.")
        muscles = [muscle for region in self.regions for muscle in region.muscles]
        if len(set(muscles)) != len(muscles):
            raise ValueError("A muscle can belong to only one map region.")

    @property
    def thresholds(self) -> tuple[Decimal, Decimal]:
        return self.moderate_from, self.high_above

    @property
    def region_by_muscle(self) -> dict[str, BodyRegion]:
        return {muscle: region for region in self.regions for muscle in region.muscles}


DEFAULT_MUSCLE_MAP_CONFIG = MuscleMapConfig()


def _exercise_id(slug: str) -> str:
    """The catalog ID of a starter exercise, derived from its slug as in ``ast_app.seed``."""
    return str(uuid5(NAMESPACE_URL, f"urn:ast:exercise:{slug}"))


BARBELL_BENCH_PRESS_ID = _exercise_id("barbell-bench-press")
BARBELL_BACK_SQUAT_ID = _exercise_id("barbell-back-squat")
BARBELL_DEADLIFT_ID = _exercise_id("barbell-deadlift")
CAPTAINS_CHAIR_LEG_RAISE_ID = _exercise_id("captains-chair-leg-raise")
HANGING_KNEE_RAISE_ID = _exercise_id("hanging-knee-raise")
# The ranges that came with version 2 of the starter catalog (DECISIONS 102). The profiles use the
# same lists. Body weight that most people move often, and the swing, whose load rarely changes.
MANY_REPETITIONS = (
    "crunch",
    "decline-sit-up",
    "back-extension",
    "bench-dip",
    "glute-bridge",
    "single-leg-calf-raise",
    "kettlebell-swing",
)
# Harder exercises for the abdominals, still without a load to add.
HARD_ABDOMINALS = ("hanging-leg-raise", "ab-wheel-rollout")
# Default dumbbell ladder per hand (user decision): 1 kg steps to 10 kg, then 2 kg steps to 50 kg.
DUMBBELL_LADDER_KG = tuple(Decimal(value) for value in (*range(1, 11), *range(12, 51, 2)))
KETTLEBELL_LADDER_KG = tuple(Decimal(value) for value in (*range(4, 17, 2), *range(20, 49, 4)))


@dataclass(frozen=True, slots=True, kw_only=True)
class ProgressionConfig:
    """Versioned rules of the next-session targets (double progression, Mode A).

    Change ``version`` when a rule or limit changes. ``model_versions`` stores the payload of each
    version with its hash, so a changed payload under an old version is refused.
    """

    version: str = "ast-progression-v5"
    # Repetition ranges: the user's setting, else a default per exercise, else the general default.
    default_rep_range: tuple[int, int] = (8, 10)
    # Heavy barbell lifts default to 5–8 (user decisions, 2026-12-21).
    exercise_rep_ranges: tuple[tuple[str, int, int], ...] = (
        (BARBELL_BENCH_PRESS_ID, 5, 8),
        (BARBELL_BACK_SQUAT_ID, 5, 8),
        (BARBELL_DEADLIFT_ID, 5, 8),
        # v2 (DECISIONS 069): abdominals with body weight progress only by repetitions.
        (CAPTAINS_CHAIR_LEG_RAISE_ID, 12, 20),
        (HANGING_KNEE_RAISE_ID, 12, 20),
        # v3: only exercises that version 2 of the starter catalog added.
        (_exercise_id("barbell-sumo-deadlift"), 5, 8),
        *((_exercise_id(slug), 12, 20) for slug in MANY_REPETITIONS),
        *((_exercise_id(slug), 8, 15) for slug in HARD_ABDOMINALS),
    )
    max_repetitions: int = 20
    min_sessions: int = 2
    # Rhythm T: median of the last gaps between distinct training dates, or the default.
    rhythm_gaps: int = 3
    min_rhythm_gaps: int = 2
    default_rhythm_days: int = 7
    # Active group: days since the last session <= max(active_days, active_factor x T).
    active_days: int = 42
    active_factor: Decimal = Decimal(3)
    # Gap: days > max(gap_days, gap_factor x T), no load increase. Break: days > max(break_days,
    # break_factor x T), recalibration at (1 - break_reduction).
    gap_days: int = 14
    gap_factor: Decimal = Decimal("1.5")
    break_days: int = 28
    break_factor: Decimal = Decimal(2)
    break_reduction: Decimal = Decimal("0.10")
    decline_reduction: Decimal = Decimal("0.05")
    # Far outside the range: median repetitions >= upper + margin, or <= lower - margin.
    far_above_margin: int = 2
    far_below_margin: int = 3
    discomfort_hold_from: int = 2
    target_rir: Decimal = Decimal(2)
    # Caution: the top reached with every set at RIR <= this value (or failure) holds the load once.
    effort_caution_rir: Decimal = Decimal(1)
    # Recalibration aims at the lower bound plus this many repetitions in reserve.
    recalibration_reserve_reps: int = 2
    # A recalibrated load is at most this share above the last working load, or one step above it when
    # the share is smaller than a step. None: no limit, as in ast-progression-v2.
    recalibration_max_rise: Decimal | None = None
    # A next load at least this share above the last one: the page says that repetitions may drop.
    large_step_share: Decimal = Decimal("0.10")
    # A next load at least this share (a third) above the last one waits until the estimate allows the
    # lower end of the range there, at the latest until every set has this many repetitions (v5).
    far_step_share: tuple[int, int] = (1, 3)
    far_step_max_reps: int = 20
    # A time off counts for another line of a plan until the exercise was done on this many days since:
    # enough that each of three modules starts lighter on its first day. A plan whose order names the
    # exercise more often needs as many days as that (v5).
    back_after_days: int = 3
    set_count_sessions: int = 3
    # Load candidates without device settings: a grid step, or a ladder for these types.
    default_grid_step_kg: Decimal = Decimal("2.5")
    dumbbell_ladder_kg: tuple[Decimal, ...] = DUMBBELL_LADDER_KG
    kettlebell_ladder_kg: tuple[Decimal, ...] = KETTLEBELL_LADDER_KG
    # Minimum change of a load (user decision): barbell, dumbbell light and heavy, everything else.
    barbell_min_step_kg: Decimal = Decimal("2.5")
    dumbbell_light_min_step_kg: Decimal = Decimal(1)
    dumbbell_light_up_to_kg: Decimal = Decimal(10)
    dumbbell_heavy_min_step_kg: Decimal = Decimal(2)
    other_min_step_kg: Decimal = Decimal(2)
    # Warm-ups for heavy barbell exercises: (share of the target, repetitions).
    warm_up_min_load_kg: Decimal = Decimal(40)
    warm_up_sets: tuple[tuple[Decimal, int], ...] = ((Decimal("0.50"), 5), (Decimal("0.70"), 3))
    warm_up_heavy_from_kg: Decimal = Decimal(100)
    warm_up_heavy_set: tuple[Decimal, int] = (Decimal("0.85"), 1)
    warm_up_step_kg: Decimal = Decimal("2.5")
    bar_kg: Decimal = Decimal(20)
    # Outcome: equal load within this tolerance; "modified" within this share of the target.
    outcome_load_tolerance_kg: Decimal = Decimal("0.01")
    outcome_modified_share: Decimal = Decimal("0.10")

    def __post_init__(self) -> None:
        ranges = [self.default_rep_range, *(item[1:] for item in self.exercise_rep_ranges)]
        if any(not 1 <= low < high <= self.max_repetitions for low, high in ranges):
            raise ValueError("Repetition ranges must satisfy 1 <= lower < upper <= maximum.")
        if self.min_sessions < 2:
            raise ValueError("Progression compares at least two sessions.")
        if not 1 <= self.min_rhythm_gaps <= self.rhythm_gaps or self.default_rhythm_days < 1:
            raise ValueError("The rhythm needs at least one gap and a positive default.")
        if not 0 < self.gap_days < self.break_days <= self.active_days:
            raise ValueError("Day limits must satisfy 0 < gap < break <= active.")
        if not 0 < self.gap_factor <= self.break_factor <= self.active_factor:
            raise ValueError("Rhythm factors must satisfy 0 < gap <= break <= active.")
        if not all(0 < share < 1 for share in (self.break_reduction, self.decline_reduction)):
            raise ValueError("Reductions must lie between 0 and 1.")
        if self.recalibration_max_rise is not None and not 0 < self.recalibration_max_rise < 1:
            raise ValueError("The largest rise must lie between 0 and 1.")
        part, whole = self.far_step_share
        if not 0 < part < whole or not 1 < self.far_step_max_reps <= self.max_repetitions:
            raise ValueError("A far step needs a share below 1 and an end within the repetitions.")
        if self.back_after_days < 1:
            raise ValueError("A time off ends after at least one day with the exercise.")
        steps = (
            self.default_grid_step_kg,
            self.barbell_min_step_kg,
            self.dumbbell_light_min_step_kg,
            self.dumbbell_heavy_min_step_kg,
            self.other_min_step_kg,
            self.warm_up_step_kg,
        )
        if any(step <= 0 for step in steps):
            raise ValueError("Steps must be positive.")
        for ladder in (self.dumbbell_ladder_kg, self.kettlebell_ladder_kg):
            if not ladder or list(ladder) != sorted(set(ladder)) or ladder[0] <= 0:
                raise ValueError("A ladder must be positive, sorted and without repeats.")

    def payload(self) -> dict[str, object]:
        """Every parameter as plain JSON values, in a stable order, for storage and hashing."""
        found = {name: _plain(getattr(self, name)) for name in self.__dataclass_fields__}
        if self.recalibration_max_rise is None:
            # Added after ast-progression-v2, whose stored payload and hash do not have it.
            del found["recalibration_max_rise"]
        return found

    def payload_hash(self) -> str:
        text = json.dumps(self.payload(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _plain(value: object) -> object:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, tuple):
        return [_plain(item) for item in value]
    return value


DEFAULT_PROGRESSION_CONFIG = ProgressionConfig()
