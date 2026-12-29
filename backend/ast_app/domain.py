import unicodedata
from enum import StrEnum


class ProfileName(StrEnum):
    """The training profiles (``planning/profiles.py``). Hybrid is the default."""

    HYBRID = "hybrid"
    STRENGTH = "strength"
    HYPERTROPHY = "hypertrophy"
    MAINTENANCE = "maintenance"


class EquipmentType(StrEnum):
    BARBELL = "barbell"
    DUMBBELL = "dumbbell"
    KETTLEBELL = "kettlebell"
    MACHINE = "machine"
    CABLE = "cable"
    BODYWEIGHT = "bodyweight"
    BAND = "band"
    OTHER = "other"
    UNKNOWN = "unknown"


class LoadingConvention(StrEnum):
    TOTAL = "total"
    PER_HAND = "per_hand"
    PER_SIDE = "per_side"
    BODYWEIGHT = "bodyweight"
    ADDED = "added"
    ASSISTANCE = "assistance"
    UNKNOWN = "unknown"


class Execution(StrEnum):
    BILATERAL = "bilateral"
    UNILATERAL = "unilateral"
    UNKNOWN = "unknown"


class Mechanics(StrEnum):
    COMPOUND = "compound"
    ISOLATION = "isolation"
    UNKNOWN = "unknown"


class ExerciseStatus(StrEnum):
    ACTIVE = "active"
    PENDING = "pending"
    MERGED = "merged"


class RequestStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    MERGED = "merged"


class WorkoutStatus(StrEnum):
    DRAFT = "draft"
    COMPLETED = "completed"


class SetType(StrEnum):
    WARM_UP = "warm_up"
    WORKING = "working"
    BACK_OFF = "back_off"
    DROP = "drop"
    AMRAP = "amrap"
    FAILED_ATTEMPT = "failed_attempt"


class SetStatus(StrEnum):
    PLANNED = "planned"
    COMPLETED = "completed"
    FAILED = "failed"


class MuscleRole(StrEnum):
    PRIMARY = "primary"
    SECONDARY = "secondary"


class MuscleGroup(StrEnum):
    CHEST = "chest"
    SHOULDERS = "shoulders"
    ARMS = "arms"
    CORE = "core"
    BACK = "back"
    HIPS = "hips"
    LEGS = "legs"
    NECK = "neck"


class MuscleView(StrEnum):
    FRONT = "front"
    BACK = "back"
    BOTH = "both"


class RecommendationStatus(StrEnum):
    """A saved target is open until its next session, or superseded by a newer saved target."""

    OPEN = "open"
    EVALUATED = "evaluated"
    SUPERSEDED = "superseded"


class GoalRecordStatus(StrEnum):
    """The stored status of a goal. "Reached" and "expired" are computed on request (V0.4)."""

    ACTIVE = "active"
    ABANDONED = "abandoned"


class PlanMuscle(StrEnum):
    """What a line of an own plan can train instead of a named exercise.

    Each stands for one region of the muscle map or for several (``planning/own_plan.py``).
    """

    CHEST = "chest"
    BACK = "back"
    LATS = "lats"
    UPPER_BACK = "upper_back"
    SHOULDERS = "shoulders"
    ARMS = "arms"
    BICEPS = "biceps"
    TRICEPS = "triceps"
    FOREARMS = "forearms"
    ABDOMINALS = "abdominals"
    OBLIQUES = "obliques"
    LOWER_BACK = "lower_back"
    TRAPS = "traps_neck"
    LEGS = "legs"
    QUADRICEPS = "quadriceps"
    HAMSTRINGS = "hamstrings"
    GLUTES = "glutes"
    ADDUCTORS = "adductors"
    CALVES = "calves"


class CardioKind(StrEnum):
    POOL = "pool"
    RUN = "run"
    TREADMILL = "treadmill"
    BIKE = "bike"
    ELLIPTICAL = "elliptical"
    OTHER = "other"


class ProposalStatus(StrEnum):
    """A saved next-workout proposal (V0.5a). MODIFIED is accepted with swapped exercises.

    Whether it was trained is computed on request, never stored.
    """

    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    MODIFIED = "modified"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


# Readiness of a workout: hours of sleep, and ratings such as energy and soreness.
MAX_SLEEP_HOURS = 24
MIN_RATING = 1
MAX_RATING = 5

# Heuristic volume-accounting coefficients, not EMG or hypertrophy measurements.
DEFAULT_MUSCLE_WEIGHTS = {MuscleRole.PRIMARY: 1.0, MuscleRole.SECONDARY: 0.5}

# Plausibility bounds that catch entry errors such as a missing decimal separator.
MAX_BODY_MASS_KG = 500
MAX_CIRCUMFERENCE_CM = 300
MAX_CARDIO_SECONDS = 24 * 60 * 60
MAX_CARDIO_METRES = 1_000_000
CIRCUMFERENCE_FIELDS = (
    "neck_cm",
    "chest_cm",
    "waist_cm",
    "hips_cm",
    "arm_cm",
    "thigh_cm",
    "calf_cm",
)


def normalize_name(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value.casefold())
    characters = (
        character if character.isalnum() else " "
        for character in folded
        if not unicodedata.category(character).startswith("M")
    )
    return " ".join("".join(characters).split())


# Letters that Unicode does not decompose into a base letter and a mark.
UNDECOMPOSED_LETTERS = str.maketrans({"ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "ø": "o", "Ø": "O"})


def personal_name_key(value: str) -> str:
    """The key of a notebook name and of a personal alias: ``normalize_name`` that also folds
    letters without a decomposition, so "Łydki" and "Lydki" are one name.

    Catalog keys keep ``normalize_name``; changing them would need a data migration. The search of
    the catalog folds them while it reads.
    """
    return normalize_name(value.translate(UNDECOMPOSED_LETTERS))
