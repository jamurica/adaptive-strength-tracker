"""What the demo shows with the rules of today, for the regression test of the profile Hybrid.

``data/hybrid_results.json`` was written by this file with the code of ``main`` before the training
profiles existed (V0.5a, ``ast-plan-v2``, ``ast-progression-v2``, ``ast-muscle-map-v2``). Hybrid must
give the same. Written again with ``ast-plan-v3`` and ``ast-progression-v3`` for version 2 of the
starter catalog: of its 27 proposals only substitutes, one note about them and the names of the
rules changed. Written again with ``ast-plan-v4``, and with ``ast-progression-v5`` and ``-v6``: only the
names of the rules changed. Write it again only when the rules get a new version, never to make a test pass:

    .\\.venv\\Scripts\\python.exe tests\\hybrid_results.py
"""

import json
import sys
import tempfile
from collections.abc import Iterator, Mapping
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
RESULTS = Path(__file__).with_name("data") / "hybrid_results.json"
API = "/api/v1"
# From the day after the last workout of the demo back over its whole history.
LAST = date(2026, 12, 16)
DAYS = tuple(LAST + timedelta(days=1 - back) for back in (0, 1, 5, 13, 30, 44, 71, 100, 130))
SIZES: tuple[Mapping[str, int], ...] = (
    {},
    {"exercises": 7, "sets": 2},
    {"exercises": 3, "sets": 5},
)


def named(group: Mapping[str, Any]) -> str:
    parts = (group["exercise_name"], group["equipment_name"], group["loading_convention"])
    return " · ".join(part for part in parts if part)


def exercise(item: Mapping[str, Any]) -> list[Any]:
    return [named(item["group"])] + [
        item[name]
        for name in ("sets", "rep_low", "rep_high", "target_reps", "load_kg", "target_rir")
    ]


def proposal(found: Mapping[str, Any]) -> dict[str, Any]:
    size = found["size"]
    return {
        "version": found["version"],
        "size": [size["exercises"], size["sets"], size["sessions_per_week"], size["workouts"]],
        "items": [
            [item["place"], *exercise(item), item["reasons"]]
            + [exercise(other) for other in item["substitutes"]]
            for item in found["items"]
        ],
        "notes": found["notes"],
        "regions": [list(region.values()) for region in found["regions"]],
    }


def collected(client: TestClient) -> Iterator[tuple[str, Any]]:
    """Proposals, targets, maps and goals at several dates, without identities."""

    def get(path: str, **query: object) -> Any:
        response = client.get(API + path, params=query)
        assert response.status_code == 200, response.text
        return response.json()

    for day in DAYS:
        for size in SIZES:
            found = get("/planning/next-workout", as_of=day, gym="any", **size)
            yield f"proposal {day} {dict(size) or 'usual'}", proposal(found["proposal"])
        targets = get("/progression/next-session", as_of=day)
        yield (
            f"targets {day}",
            [targets["version"]]
            + [
                [named(item["group"]), item["action"], item["target"]]
                + [[item["rep_range"][name] for name in ("low", "high", "source")], item["reasons"]]
                for item in targets["groups"]
            ],
        )
        for period in ("7", "28"):
            found = get("/analytics/muscle-map", as_of=day, period=period)
            yield (
                f"map {day} {period}",
                [list(found["map_rules"].values())]
                + [
                    [region["region"], region["level"], region["weighted_sets_per_week"]]
                    for region in found["regions"]
                ],
            )
        skipped = {"id", "group", "best", "created_at", "updated_at", "revision", "as_of"}
        yield (
            f"goals {day}",
            [
                [named(goal["group"]), {k: v for k, v in goal.items() if k not in skipped}]
                for goal in get("/goals", as_of=day)
            ],
        )


def main() -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    from ast_app.config import Settings
    from ast_app.main import create_app
    from seed_demo import create_demo_database

    with tempfile.TemporaryDirectory(prefix="ast-hybrid-", ignore_cleanup_errors=True) as folder:
        path = Path(folder) / "ast-demo.sqlite3"
        create_demo_database(path)
        settings = Settings(database_url=f"sqlite:///{path.as_posix()}", _env_file=None)
        with TestClient(
            create_app(settings), base_url="http://127.0.0.1", client=("127.0.0.1", 50000)
        ) as client:
            results = dict(collected(client))
    RESULTS.parent.mkdir(exist_ok=True)
    lines = ",\n".join(
        f"{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in results.items()
    )
    RESULTS.write_text("{\n" + lines + "\n}\n", encoding="utf-8", newline="\n")
    print(f"Wrote {len(results)} results to {RESULTS}.")


if __name__ == "__main__":
    main()
