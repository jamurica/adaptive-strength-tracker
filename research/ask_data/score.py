"""Questions with their expected outcomes, and the measures of the protocol."""

import json
from collections.abc import Iterable
from dataclasses import dataclass
from math import sqrt
from pathlib import Path
from statistics import median


@dataclass(frozen=True)
class Question:
    id: str
    lang: str
    style: tuple[str, ...]
    text: str
    expect: tuple[dict, ...]

    @property
    def refusal(self) -> bool:
        return "refuse" in self.expect[0]


def read_questions(path: Path) -> list[Question]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [
        Question(row["id"], row["lang"], tuple(row["style"]), row["question"], tuple(row["expect"]))
        for row in map(json.loads, filter(None, lines))
    ]


def verdict(question: Question, outcome: dict) -> str:
    """right, wrong_answer (given with certainty) or wrong_refusal (AST only says that it cannot)."""
    if "refuse" in outcome:
        # The reason is reported apart and does not decide.
        return "right" if any("refuse" in item for item in question.expect) else "wrong_refusal"
    return "right" if outcome in question.expect else "wrong_answer"


def wilson(hits: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if not total:
        return 0.0, 1.0
    share, square = hits / total, z * z / total
    middle = (share + square / 2) / (1 + square)
    half = z * sqrt(share * (1 - share) / total + square / (4 * total)) / (1 + square)
    return max(0.0, middle - half), min(1.0, middle + half)


def share(hits: int, total: int) -> dict:
    low, high = wilson(hits, total)
    return {
        "hits": hits,
        "of": total,
        "percent": round(100 * hits / total, 1) if total else None,
        "interval": [round(100 * low, 1), round(100 * high, 1)],
    }


def measures(questions: Iterable[Question], rows: list[dict]) -> dict:
    """``rows`` has for each question its outcome and the seconds to the finished answer."""
    questions = list(questions)
    verdicts = [verdict(item, row["outcome"]) for item, row in zip(questions, rows, strict=True)]
    pairs = list(zip(questions, verdicts, strict=True))

    def right(chosen: list[tuple[Question, str]]) -> dict:
        return share(sum(found == "right" for _item, found in chosen), len(chosen))

    wrong = verdicts.count("wrong_answer")
    answers = sum("refuse" not in row["outcome"] for row in rows)
    seconds = [row["seconds"] for row in rows]
    result = {
        "right": right(pairs),
        "wrong_answers": share(wrong, len(pairs)),
        "right_refusals": right([pair for pair in pairs if pair[0].refusal]),
        "median_seconds": round(median(seconds), 3),
        "slowest_seconds": round(max(seconds), 3),
        "right_answers": right([pair for pair in pairs if not pair[0].refusal]),
        "wrong_of_answers_given": share(wrong, answers),
        "same_reason": sum(
            item.refusal and row["outcome"].get("refuse") in [e.get("refuse") for e in item.expect]
            for item, row in zip(questions, rows, strict=True)
        ),
        "by_language": {
            name: right([pair for pair in pairs if pair[0].lang == name]) for name in ("pl", "en")
        },
        "by_kind": {
            name: right([pair for pair in pairs if kind(pair[0]) == name])
            for name in sorted({kind(item) for item in questions})
        },
    }
    result["meets"] = {
        "right": 10 * result["right"]["hits"] >= 9 * len(pairs),
        "wrong_answers": 100 * wrong <= 3 * len(pairs),
        "right_refusals": 10 * result["right_refusals"]["hits"]
        >= 9 * result["right_refusals"]["of"],
        "median_seconds": median(seconds) <= 5,
    }
    return result


def kind(question: Question) -> str:
    first = question.expect[0]
    return first.get("query") or f"refuse: {first['refuse']}"
