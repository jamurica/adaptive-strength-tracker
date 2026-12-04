import unicodedata
from enum import StrEnum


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


def normalize_name(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value.casefold())
    characters = (
        character if character.isalnum() else " "
        for character in folded
        if not unicodedata.category(character).startswith("M")
    )
    return " ".join("".join(characters).split())
