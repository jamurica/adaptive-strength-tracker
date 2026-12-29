"""Issues reported by the notebook notation parser.

An issue has a stable code, which clients translate, and an English message for API readers. An
error blocks adding or importing; a warning is shown and does not block. Nothing ambiguous is
guessed: the parser reports it and the user rewrites the text or decides in the preview.
"""

from dataclasses import dataclass
from enum import StrEnum


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"


class IssueCode(StrEnum):
    # Set grammar.
    EMPTY_ENTRY = "empty_entry"
    UNRECOGNIZED_TEXT = "unrecognized_text"
    UNBALANCED_PARENTHESIS = "unbalanced_parenthesis"
    EMPTY_PARENTHESES = "empty_parentheses"
    MARK_WITHOUT_SET = "mark_without_set"
    WEIGHT_WITHOUT_REPETITIONS = "weight_without_repetitions"
    WEIGHT_MISSING = "weight_missing"
    WEIGHT_FOR_BODYWEIGHT = "weight_for_bodyweight"
    PLUS_REQUIRES_ASSISTANCE = "plus_requires_assistance"
    PLUS_ON_REPETITIONS = "plus_on_repetitions"
    AMBIGUOUS_MULTIPLICATION = "ambiguous_multiplication"
    AMBIGUOUS_DECIMAL_COMMA = "ambiguous_decimal_comma"
    INVALID_REPETITIONS = "invalid_repetitions"
    ZERO_REPETITIONS = "zero_repetitions"
    MANY_REPETITIONS = "many_repetitions"
    NUMBER_OUT_OF_RANGE = "number_out_of_range"
    INVALID_RIR = "invalid_rir"
    INVALID_COUNT = "invalid_count"
    COUNT_WITH_EFFORT = "count_with_effort"
    CONFLICTING_MARKS = "conflicting_marks"
    # Notebook structure.
    EXERCISE_BEFORE_DATE = "exercise_before_date"
    INVALID_DATE = "invalid_date"
    FUTURE_DATE = "future_date"
    DATE_LINE_WITH_SETS = "date_line_with_sets"
    YEAR_ROLLOVER = "year_rollover"
    SETS_WITHOUT_EXERCISE = "sets_without_exercise"
    NAME_WITHOUT_SETS = "name_without_sets"
    LINE_WITHOUT_SETS = "line_without_sets"
    NAME_TOO_LONG = "name_too_long"
    SETS_IN_NAME = "sets_in_name"
    WORKOUT_WITHOUT_EXERCISES = "workout_without_exercises"
    STRAY_BRACE = "stray_brace"
    NESTED_SUPERSET = "nested_superset"
    UNCLOSED_SUPERSET = "unclosed_superset"
    SUPERSET_WITHOUT_BRACE = "superset_without_brace"
    # The readiness line of a workout.
    INVALID_SLEEP = "invalid_sleep"
    INVALID_ENERGY = "invalid_energy"
    INVALID_SORENESS = "invalid_soreness"
    UNRECOGNIZED_READINESS = "unrecognized_readiness"
    READINESS_TEXT = "readiness_text"
    REPEATED_READINESS = "repeated_readiness"
    READINESS_BEFORE_DATE = "readiness_before_date"
    DATE_LINE_WITH_READINESS = "date_line_with_readiness"
    READINESS_OF_CARDIO = "readiness_of_cardio"


WARNINGS = frozenset(
    {
        IssueCode.MANY_REPETITIONS,
        IssueCode.YEAR_ROLLOVER,
        IssueCode.NAME_WITHOUT_SETS,
        IssueCode.LINE_WITHOUT_SETS,
        IssueCode.WORKOUT_WITHOUT_EXERCISES,
        IssueCode.READINESS_TEXT,
        IssueCode.READINESS_OF_CARDIO,
    }
)

# Issues of a readiness line. They go when the workout itself is skipped.
READINESS_ISSUES = frozenset(
    {
        IssueCode.INVALID_SLEEP,
        IssueCode.INVALID_ENERGY,
        IssueCode.INVALID_SORENESS,
        IssueCode.UNRECOGNIZED_READINESS,
        IssueCode.READINESS_TEXT,
        IssueCode.REPEATED_READINESS,
        IssueCode.DATE_LINE_WITH_READINESS,
    }
)

# Issues whose cause is the loading convention. The notebook preview leaves them out while an
# exercise name is not resolved, because the convention follows the exercise chosen for it.
CONVENTION_DEPENDENT = frozenset(
    {
        IssueCode.WEIGHT_WITHOUT_REPETITIONS,
        IssueCode.WEIGHT_MISSING,
        IssueCode.WEIGHT_FOR_BODYWEIGHT,
        IssueCode.PLUS_REQUIRES_ASSISTANCE,
        IssueCode.PLUS_ON_REPETITIONS,
    }
)

MESSAGES = {
    IssueCode.EMPTY_ENTRY: "Empty entry between separators.",
    IssueCode.UNRECOGNIZED_TEXT: "Text that is not part of the notation.",
    IssueCode.UNBALANCED_PARENTHESIS: "A parenthesis is not closed or not opened.",
    IssueCode.EMPTY_PARENTHESES: "Empty parentheses.",
    IssueCode.MARK_WITHOUT_SET: "A mark or note without a set before it.",
    IssueCode.WEIGHT_WITHOUT_REPETITIONS: "A weight without repetitions: no set follows it.",
    IssueCode.WEIGHT_MISSING: "Repetitions without a weight.",
    IssueCode.WEIGHT_FOR_BODYWEIGHT: "Bodyweight sets record no weight.",
    IssueCode.PLUS_REQUIRES_ASSISTANCE: "+N means kilograms of assistance; the convention is not assistance.",
    IssueCode.PLUS_ON_REPETITIONS: "A number after a set is a repetition count and takes no +.",
    IssueCode.AMBIGUOUS_MULTIPLICATION: "Three factors: use (n) for repeated sets, as in 80x8(3).",
    IssueCode.AMBIGUOUS_DECIMAL_COMMA: (
        "A comma before a single digit and x, as in 72,5x8: write 72.5x8 for a decimal, or "
        "72, 5x8 for two weights."
    ),
    IssueCode.INVALID_REPETITIONS: "Repetitions must be whole or end in .5.",
    IssueCode.ZERO_REPETITIONS: "A completed set needs at least one repetition.",
    IssueCode.MANY_REPETITIONS: "More than 30 repetitions in one set: check the number.",
    IssueCode.NUMBER_OUT_OF_RANGE: "A weight or repetition count above 1000.",
    IssueCode.INVALID_RIR: "RIR must be between 0 and 10 in steps of 0.5.",
    IssueCode.INVALID_COUNT: "A set count must be between 1 and 20.",
    IssueCode.COUNT_WITH_EFFORT: (
        "A count with an effort mark is ambiguous: write the sets separately, as in 80x8(2), 8(!)."
    ),
    IssueCode.CONFLICTING_MARKS: "Marks that contradict each other or repeat on one set.",
    IssueCode.EXERCISE_BEFORE_DATE: "An exercise before the first date line.",
    IssueCode.INVALID_DATE: "Not a calendar date.",
    IssueCode.FUTURE_DATE: "A date after today: change the year or the date.",
    IssueCode.DATE_LINE_WITH_SETS: "A date line with sets: put the exercise on its own line.",
    IssueCode.YEAR_ROLLOVER: "The date is earlier in the calendar than the one before: next year.",
    IssueCode.SETS_WITHOUT_EXERCISE: "Sets without an exercise name above them.",
    IssueCode.NAME_WITHOUT_SETS: "An exercise name without sets: skipped.",
    IssueCode.LINE_WITHOUT_SETS: "A line without sets: skipped.",
    IssueCode.NAME_TOO_LONG: "An exercise name can be up to 120 characters.",
    IssueCode.SETS_IN_NAME: (
        "Sets inside the exercise name: put a space or a colon between the name and its sets."
    ),
    IssueCode.WORKOUT_WITHOUT_EXERCISES: "A date without exercises: skipped.",
    IssueCode.STRAY_BRACE: "A brace without a superset.",
    IssueCode.NESTED_SUPERSET: "A superset inside a superset.",
    IssueCode.UNCLOSED_SUPERSET: "A superset without its closing brace.",
    IssueCode.SUPERSET_WITHOUT_BRACE: "A superset needs { after its name.",
    IssueCode.INVALID_SLEEP: (
        "Sleep must be a number of hours from 0 to 24, with a dot for decimals, as in 7.5."
    ),
    IssueCode.INVALID_ENERGY: "Energy must be a whole number from 1 to 5.",
    IssueCode.INVALID_SORENESS: "Soreness must be a whole number from 1 to 5.",
    IssueCode.UNRECOGNIZED_READINESS: (
        "A readiness line takes only sleep, energy and soreness, each with its number."
    ),
    IssueCode.READINESS_TEXT: "Text beside sleep, energy and soreness: skipped.",
    IssueCode.REPEATED_READINESS: "This readiness value is already given for the workout.",
    IssueCode.READINESS_BEFORE_DATE: "A readiness line before the first date line.",
    IssueCode.DATE_LINE_WITH_READINESS: (
        "A date line with readiness: put sleep, energy and soreness on their own line."
    ),
    IssueCode.READINESS_OF_CARDIO: (
        "Sleep, energy and soreness belong to a strength workout. This day has only cardio: skipped."
    ),
}


@dataclass(frozen=True)
class Issue:
    """A finding at characters ``start``..``end`` of the parsed text, or of a notebook line."""

    code: IssueCode
    start: int
    end: int
    token: str
    line: int | None = None
    column: int | None = None

    @property
    def severity(self) -> Severity:
        return Severity.WARNING if self.code in WARNINGS else Severity.ERROR

    @property
    def message(self) -> str:
        return MESSAGES[self.code]
