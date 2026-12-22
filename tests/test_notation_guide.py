"""Every example in docs/NOTEBOOK_NOTATION.md is a test.

An example is a fenced block ``notation`` (one exercise, optional ``convention=…``) or ``notebook``
(``year=…``, ``today=…`` and optional ``bodyweight=…``, ``added=…`` or ``assistance=…`` naming an
exercise), immediately followed by a fenced ``result`` block with the canonical rendering.
"""

import re
import shlex
from datetime import date
from pathlib import Path

import pytest
from ast_app.domain import LoadingConvention
from ast_app.notation import parse_notebook, parse_sets
from ast_app.notation.render import render_document, render_parse

GUIDE = Path(__file__).resolve().parents[1] / "docs" / "NOTEBOOK_NOTATION.md"
FENCE = re.compile(r"^```(?P<kind>[\w-]*)(?P<options>[^\n]*)\n(?P<body>.*?)^```\s*$", re.M | re.S)


def guide_blocks() -> list[tuple[str, str, str, int]]:
    text = GUIDE.read_text(encoding="utf-8")
    return [
        (
            match.group("kind"),
            match.group("options").strip(),
            match.group("body"),
            text.count("\n", 0, match.start()) + 1,
        )
        for match in FENCE.finditer(text)
    ]


def examples() -> list[tuple[str, str, str, str, int]]:
    blocks = guide_blocks()
    pairs = []
    for index, (kind, options, body, line) in enumerate(blocks):
        if kind not in ("notation", "notebook"):
            continue
        following = blocks[index + 1] if index + 1 < len(blocks) else None
        assert following is not None and following[0] == "result", (
            f"The example at line {line} of the guide has no result block after it."
        )
        pairs.append((kind, options, body, following[2], line))
    return pairs


EXAMPLES = examples()


def option_values(options: str) -> dict[str, str]:
    values = {}
    for token in shlex.split(options):
        key, _, value = token.partition("=")
        values[key] = value
    return values


def rendered(kind: str, options: str, body: str) -> list[str]:
    values = option_values(options)
    if kind == "notation":
        convention = LoadingConvention(values.get("convention", "total"))
        return render_parse(parse_sets(body.rstrip("\n"), convention))
    conventions = {
        values[name].casefold(): LoadingConvention(name)
        for name in ("bodyweight", "added", "assistance")
        if name in values
    }
    document = parse_notebook(
        body, year=int(values["year"]), today=date.fromisoformat(values["today"])
    )
    return render_document(
        document,
        lambda exercise: conventions.get(exercise.name.casefold(), LoadingConvention.TOTAL),
    )


def test_the_guide_has_examples_of_both_kinds() -> None:
    kinds = {kind for kind, *_ in EXAMPLES}
    assert kinds == {"notation", "notebook"}
    assert len(EXAMPLES) >= 40


@pytest.mark.parametrize(
    ("kind", "options", "body", "expected", "line"),
    EXAMPLES,
    ids=[f"line-{example[4]}" for example in EXAMPLES],
)
def test_guide_example(kind: str, options: str, body: str, expected: str, line: int) -> None:
    assert rendered(kind, options, body) == expected.rstrip("\n").split("\n")
