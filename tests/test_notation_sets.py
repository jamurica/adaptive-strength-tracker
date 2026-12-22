"""Set grammar of the notebook notation (pure package ``ast_app.notation``)."""

import ast
import sys
from pathlib import Path

import ast_app.notation as notation_package
import pytest
from ast_app.domain import LoadingConvention, SetType
from ast_app.notation import IssueCode, ParsedSet, Severity, parse_sets
from ast_app.notation.issues import MESSAGES, WARNINGS

NOTATION = Path(notation_package.__file__).resolve().parent
TOTAL = LoadingConvention.TOTAL


def values(text: str, convention: LoadingConvention = TOTAL) -> list[tuple]:
    parsed = parse_sets(text, convention)
    assert not parsed.issues, parsed.issues
    return [(item.weight_kg, item.repetitions, item.rir) for item in parsed.sets]


def codes(text: str, convention: LoadingConvention = TOTAL) -> list[IssueCode]:
    parsed = parse_sets(text, convention)
    assert parsed.has_errors
    return [issue.code for issue in parsed.issues]


def test_the_users_examples() -> None:
    assert values("80x8, 75x9,9") == [(80, 8, None), (75, 9, None), (75, 9, None)]
    assert values("70, 75x9") == [(70, 9, None), (75, 9, None)]


def test_sets_are_completed_working_sets_with_float_weights() -> None:
    (item,) = parse_sets("72.5x8").sets
    assert item == ParsedSet(
        weight_kg=72.5,
        repetitions=8,
        rir=None,
        muscular_failure=None,
        notes=None,
        set_type=SetType.WORKING,
        start=0,
        end=6,
    )


def test_separators_spacing_and_letter_case() -> None:
    expected = [(100, 5, None)] * 3
    assert values("100x5,100 X 5 , 100×5") == expected
    assert values("  100x5\t, 100x5 ,100x5  ") == expected


def test_leading_weights_take_the_next_sets_repetitions_and_keep_their_marks() -> None:
    parsed = parse_sets("60(warm), 70 r3, 80x5")
    assert [(item.weight_kg, item.repetitions, item.rir, item.notes) for item in parsed.sets] == [
        (60, 5, None, "warm"),
        (70, 5, 3.0, None),
        (80, 5, None, None),
    ]


def test_groups_end_at_semicolons_and_new_lines() -> None:
    expected = [(60, 10, None), (70, 10, None), (75, 8, None), (80, 8, None), (80, 7, None)]
    assert values("60, 70x10; 75, 80x8, 7") == expected
    assert values("60, 70x10\n75, 80x8, 7") == expected
    assert values("60, 70x10\r\n\n75, 80x8, 7;") == expected


def test_a_number_after_a_set_is_always_repetitions_within_a_group() -> None:
    assert values("80x8, 25, 90x5") == [(80, 8, None), (80, 25, None), (90, 5, None)]
    assert values("80x8; 85, 90x5") == [(80, 8, None), (85, 5, None), (90, 5, None)]


def test_a_trailing_comma_is_ignored() -> None:
    assert values("80x8,") == [(80, 8, None)]
    assert values("80x8, 7,\n75x9,") == [(80, 8, None), (80, 7, None), (75, 9, None)]
    assert values("70, 75x9, ;") == [(70, 9, None), (75, 9, None)]


def test_the_previous_weight_does_not_cross_a_group() -> None:
    assert codes("80x8; 7") == [IssueCode.WEIGHT_WITHOUT_REPETITIONS]


def test_count_repeats_the_set_and_its_note() -> None:
    parsed = parse_sets("100x5(3)(belt), 4")
    assert [(item.repetitions, item.notes) for item in parsed.sets] == [
        (5, "belt"),
        (5, "belt"),
        (5, "belt"),
        (4, None),
    ]
    assert values("100x5(20)") == [(100, 5, None)] * 20


def test_effort_marks() -> None:
    parsed = parse_sets("80x8(!), 80x8(X), 80x7(x), 80x8 r2, 80x8r1.5, 80x8 R0, 80x8(X)r0")
    assert [(item.rir, item.muscular_failure) for item in parsed.sets] == [
        (1.0, None),
        (0.0, True),
        (0.0, True),
        (2.0, None),
        (1.5, None),
        (0.0, None),
        (0.0, True),
    ]
    assert not parsed.issues


def test_failure_keeps_the_written_repetitions_as_completed() -> None:
    (item,) = parse_sets("80x8(X)").sets
    assert (item.repetitions, item.set_type) == (8, SetType.WORKING)


def test_missing_effort_is_unknown_never_zero() -> None:
    assert parse_sets("80x8").sets[0].rir is None


def test_half_repetitions_round_down_with_the_written_value_in_the_note() -> None:
    parsed = parse_sets("80x8.5(pause), 7.5")
    assert [(item.repetitions, item.notes) for item in parsed.sets] == [
        (8, "8.5 reps; pause"),
        (7, "7.5 reps"),
    ]
    shared = parse_sets("70, 75x9.5")
    assert [(item.repetitions, item.notes) for item in shared.sets] == [
        (9, "9.5 reps"),
        (9, "9.5 reps"),
    ]


@pytest.mark.parametrize(
    ("text", "note"),
    [
        ("80x8(pause)", "pause"),
        ("80x8(BARK!)", "BARK!"),
        ("80x8(ZA DUŻO!)", "ZA DUŻO!"),
        ("80x8( ! )", "!"),
        ("80x8(XX)", "XX"),
        ("80x8(3 sets)", "3 sets"),
        ("80x8(tempo 3:1, slow)", "tempo 3:1, slow"),
        ("80x8(a (b))", "a (b)"),
    ],
)
def test_other_parenthesized_text_is_a_note(text: str, note: str) -> None:
    (item,) = parse_sets(text).sets
    assert (item.notes, item.rir, item.muscular_failure) == (note, None, None)


def test_bodyweight_numbers_are_repetitions() -> None:
    bodyweight = LoadingConvention.BODYWEIGHT
    assert values("12, 10, 8", bodyweight) == [(None, 12, None), (None, 10, None), (None, 8, None)]
    assert values("x12, 10(!)", bodyweight) == [(None, 12, None), (None, 10, 1.0)]
    assert values("12,10;8", bodyweight) == [(None, 12, None), (None, 10, None), (None, 8, None)]
    assert codes("80x8", bodyweight) == [IssueCode.WEIGHT_FOR_BODYWEIGHT]
    assert codes("+5", bodyweight) == [IssueCode.PLUS_REQUIRES_ASSISTANCE]


def test_plus_means_assistance_only_with_the_assistance_convention() -> None:
    assistance = LoadingConvention.ASSISTANCE
    assert values("+14 x 8, 9", assistance) == [(14, 8, None), (14, 9, None)]
    assert values("+10, +14x8", assistance) == [(10, 8, None), (14, 8, None)]
    assert values("20x8", assistance) == [(20, 8, None)]
    for convention in (TOTAL, LoadingConvention.ADDED, LoadingConvention.UNKNOWN):
        assert codes("+14 x 8", convention) == [IssueCode.PLUS_REQUIRES_ASSISTANCE]
    assert codes("20x8, +5", assistance) == [IssueCode.PLUS_ON_REPETITIONS]


def test_added_and_unknown_conventions_read_weights_as_written() -> None:
    assert values("10x8, 7", LoadingConvention.ADDED) == [(10, 8, None), (10, 7, None)]
    assert values("0x12", LoadingConvention.UNKNOWN) == [(0, 12, None)]
    assert codes("x8", LoadingConvention.UNKNOWN) == [IssueCode.WEIGHT_MISSING]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("80x8(3)(!)", [IssueCode.COUNT_WITH_EFFORT]),
        ("80x8(!)(3)", [IssueCode.COUNT_WITH_EFFORT]),
        ("80x8(3) r2", [IssueCode.COUNT_WITH_EFFORT]),
        ("80x8(3)(X)", [IssueCode.COUNT_WITH_EFFORT]),
        ("80x8(!)(X)", [IssueCode.CONFLICTING_MARKS]),
        ("80x8(!) r2", [IssueCode.CONFLICTING_MARKS]),
        ("80x8(X) r1", [IssueCode.CONFLICTING_MARKS]),
        ("80x8(!)(!)", [IssueCode.CONFLICTING_MARKS]),
        ("80x8 r1 r2", [IssueCode.CONFLICTING_MARKS]),
        ("80x8(2)(3)", [IssueCode.CONFLICTING_MARKS]),
        ("80x8x3", [IssueCode.AMBIGUOUS_MULTIPLICATION]),
        ("3x8x80", [IssueCode.AMBIGUOUS_MULTIPLICATION]),
        ("72,5x8", [IssueCode.AMBIGUOUS_DECIMAL_COMMA]),
        ("72,5 x8", [IssueCode.AMBIGUOUS_DECIMAL_COMMA]),
        ("70, 72,5x8", [IssueCode.WEIGHT_WITHOUT_REPETITIONS, IssueCode.AMBIGUOUS_DECIMAL_COMMA]),
        ("80x8, 72,5x8", [IssueCode.AMBIGUOUS_DECIMAL_COMMA]),
        ("+7,5x8", [IssueCode.AMBIGUOUS_DECIMAL_COMMA]),
        ("70, 75", [IssueCode.WEIGHT_WITHOUT_REPETITIONS] * 2),
        ("80x8.3", [IssueCode.INVALID_REPETITIONS]),
        ("80x8, 7.25", [IssueCode.INVALID_REPETITIONS]),
        ("80x0", [IssueCode.ZERO_REPETITIONS]),
        ("80x0.5", [IssueCode.ZERO_REPETITIONS]),
        ("80x1001", [IssueCode.NUMBER_OUT_OF_RANGE]),
        ("80x8, 1001", [IssueCode.NUMBER_OUT_OF_RANGE]),
        ("1000.5x8", [IssueCode.NUMBER_OUT_OF_RANGE]),
        ("1001, 80x8", [IssueCode.NUMBER_OUT_OF_RANGE]),
        ("9" * 400 + "x8", [IssueCode.NUMBER_OUT_OF_RANGE]),
        ("80x8 r11", [IssueCode.INVALID_RIR]),
        ("80x8 r1.25", [IssueCode.INVALID_RIR]),
        ("80x8(0)", [IssueCode.INVALID_COUNT]),
        ("80x8(21)", [IssueCode.INVALID_COUNT]),
        ("80 kg x 8", [IssueCode.UNRECOGNIZED_TEXT]),
        ("80x8 rest", [IssueCode.UNRECOGNIZED_TEXT]),
        ("80x8kg", [IssueCode.UNRECOGNIZED_TEXT]),
        ("eighty", [IssueCode.UNRECOGNIZED_TEXT]),
        ("-5x8", [IssueCode.UNRECOGNIZED_TEXT]),
        ("80x8, (!)", [IssueCode.MARK_WITHOUT_SET]),
        ("r2, 80x8", [IssueCode.MARK_WITHOUT_SET]),
        ("80x8,,9", [IssueCode.EMPTY_ENTRY]),
        (",80x8", [IssueCode.EMPTY_ENTRY]),
        ("80x8, ,", [IssueCode.EMPTY_ENTRY]),
        ("80x8 ()", [IssueCode.EMPTY_PARENTHESES]),
        ("80x8 (pause", [IssueCode.UNBALANCED_PARENTHESIS]),
        ("x8", [IssueCode.WEIGHT_MISSING]),
    ],
)
def test_ambiguous_or_invalid_text_is_reported(text: str, expected: list[IssueCode]) -> None:
    assert codes(text) == expected


def test_a_space_after_the_comma_makes_two_weights() -> None:
    assert values("72, 5x8") == [(72, 8, None), (5, 8, None)]
    assert values("80x7,5") == [(80, 7, None), (80, 5, None)]


def test_a_comma_separates_sets_unless_one_digit_and_x_follow() -> None:
    assert values("70,75x9") == [(70, 9, None), (75, 9, None)]
    assert values("72,5, 80x8") == [(72, 8, None), (5, 8, None), (80, 8, None)]
    assert values("75x9,9") == [(75, 9, None), (75, 9, None)]
    assert values("80x8,5x8") == [(80, 8, None), (5, 8, None)]


# Set patterns from a real notebook, found in the V0.3.1 review: weights separated by commas
# without spaces, all for the repetitions after the last one. Only the numbers are kept; the
# exercise names and dates are left out, and the one written note is replaced by "note".
REVIEW_COMMA_PATTERNS = [
    ("70,80,80 x12", [70, 80, 80], 12),
    ("59,69,59 x12", [59, 69, 59], 12),
    ("40,50,50 x12 (note)", [40, 50, 50], 12),
    ("59,52,59 x12", [59, 52, 59], 12),
    ("70,70,80 x121", [70, 70, 80], 121),
    ("35,40,40 x12", [35, 40, 40], 12),
    ("40,35,35 x12", [40, 35, 35], 12),
    ("20,25x12", [20, 25], 12),
    ("25,25x12", [25, 25], 12),
    ("50,60,60 x12", [50, 60, 60], 12),
    ("53,59,59 x12", [53, 59, 59], 12),
    ("25,30 x12", [25, 30], 12),
    ("30,30,20x9", [30, 30, 20], 9),
    ("20,25,20 x12", [20, 25, 20], 12),
]


@pytest.mark.parametrize(("text", "weights", "reps"), REVIEW_COMMA_PATTERNS)
def test_review_comma_patterns_are_sets(text: str, weights: list[int], reps: int) -> None:
    parsed = parse_sets(text)
    assert not parsed.has_errors, parsed.issues
    assert [(item.weight_kg, item.repetitions) for item in parsed.sets] == [
        (weight, reps) for weight in weights
    ]
    expected = [IssueCode.MANY_REPETITIONS] if reps > 30 else []
    assert [issue.code for issue in parsed.issues] == expected


def test_many_repetitions_are_a_warning_that_does_not_block() -> None:
    parsed = parse_sets("74x121, 31")
    assert [(item.weight_kg, item.repetitions) for item in parsed.sets] == [(74, 121), (74, 31)]
    assert [(issue.code, issue.token, issue.severity) for issue in parsed.issues] == [
        (IssueCode.MANY_REPETITIONS, "74x121", Severity.WARNING),
        (IssueCode.MANY_REPETITIONS, "31", Severity.WARNING),
    ]
    assert not parsed.has_errors
    assert values("80x30, 30") == [(80, 30, None), (80, 30, None)]
    bodyweight = parse_sets("40", LoadingConvention.BODYWEIGHT)
    assert [issue.code for issue in bodyweight.issues] == [IssueCode.MANY_REPETITIONS]


def test_limits_are_inclusive_at_1000() -> None:
    parsed = parse_sets("1000x8, 999.5x1000")
    assert [(item.weight_kg, item.repetitions) for item in parsed.sets] == [
        (1000, 8),
        (999.5, 1000),
    ]
    assert [issue.code for issue in parsed.issues] == [IssueCode.MANY_REPETITIONS]


def test_a_refused_set_does_not_cascade_to_its_repetitions() -> None:
    assert codes("+14 x 8, 9") == [IssueCode.PLUS_REQUIRES_ASSISTANCE]
    assert codes("102.5 x0.75, 1") == [IssueCode.INVALID_REPETITIONS]


def test_to_failure_makes_every_set_rir_0_with_failure() -> None:
    parsed = parse_sets("60x12, 10, 50x8(2), 45x10(X), 40x9 r0", to_failure=True)
    found = [
        (item.weight_kg, item.repetitions, item.rir, item.muscular_failure) for item in parsed.sets
    ]
    assert found == [
        (60, 12, 0.0, True),
        (60, 10, 0.0, True),
        (50, 8, 0.0, True),
        (50, 8, 0.0, True),
        (45, 10, 0.0, True),
        (40, 9, 0.0, True),
    ]
    assert not parsed.issues


@pytest.mark.parametrize("text", ["60x12, 10(!)", "60x12 r2", "60x12 r0.5"])
def test_to_failure_contradicts_rir_above_0(text: str) -> None:
    parsed = parse_sets(text, to_failure=True)
    assert parsed.has_errors
    assert [issue.code for issue in parsed.issues] == [IssueCode.CONFLICTING_MARKS]


def test_an_unclosed_parenthesis_does_not_cross_a_line() -> None:
    parsed = parse_sets("80x8 (pause\n70x10")
    assert [issue.code for issue in parsed.issues] == [IssueCode.UNBALANCED_PARENTHESIS]


def test_issues_point_at_their_text() -> None:
    text = "80x8; 72,5x8; 90x5 r11"
    parsed = parse_sets(text)
    found = [(issue.code, text[issue.start : issue.end], issue.token) for issue in parsed.issues]
    assert found == [
        (IssueCode.AMBIGUOUS_DECIMAL_COMMA, "72,5x8", "72,5x8"),
        (IssueCode.INVALID_RIR, "r11", "r11"),
    ]
    assert all(issue.severity == Severity.ERROR for issue in parsed.issues)


def test_sets_point_at_their_entry() -> None:
    text = "70, 75x9(!)"
    assert [text[item.start : item.end] for item in parse_sets(text).sets] == ["70", "75x9(!)"]


def test_drop_set_marks_every_set_after_the_first() -> None:
    parsed = parse_sets("60x10, 50x8(2)", drop_set=True)
    assert [item.set_type for item in parsed.sets] == [
        SetType.WORKING,
        SetType.DROP,
        SetType.DROP,
    ]


def test_empty_text_has_no_sets_and_no_issues() -> None:
    for text in ("", "   ", "\n\n", ";"):
        parsed = parse_sets(text)
        assert (parsed.sets, parsed.issues) == ((), ())


def test_every_issue_code_has_a_message_and_a_severity() -> None:
    assert set(MESSAGES) == set(IssueCode)
    assert WARNINGS <= set(IssueCode)


def test_package_imports_only_the_standard_library_and_domain() -> None:
    for path in sorted(NOTATION.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                modules = [node.module or ""]
            else:
                continue
            for module in modules:
                root = module.split(".")[0]
                if root == "ast_app":
                    assert module.startswith("ast_app.notation") or module == "ast_app.domain", (
                        f"{path.name} imports {module}"
                    )
                else:
                    assert root in sys.stdlib_module_names, f"{path.name} imports {module}"
