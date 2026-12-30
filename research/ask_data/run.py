"""One run of the trial: every question through the chosen candidates, with the finished answers.

    .venv\\Scripts\\python.exe research\\ask_data\\run.py QUESTIONS --demo DEMO --out RESULT rules qwen

The demo database is opened for reading only. ``--sha256`` refuses a changed file of questions.
"""

import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
from contextlib import nullcontext
from datetime import UTC, date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research"))

from ast_app.config import Settings  # noqa: E402
from ast_app.domain import WorkoutStatus  # noqa: E402
from ast_app.models import Exercise, ExerciseAlias, User, Workout, WorkoutExercise  # noqa: E402
from sqlalchemy import create_engine, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from ask_data.answers import Answer, Answers  # noqa: E402
from ask_data.local_model import LocalModel, Server  # noqa: E402
from ask_data.names import Catalog  # noqa: E402
from ask_data.rules import Rules  # noqa: E402
from ask_data.score import measures, read_questions, verdict  # noqa: E402

TODAY = date(2026, 12, 16)
FILES = ROOT / ".ast-local" / "ask-your-data"
MODELS = {
    "qwen": "Qwen3.5-4B-Q4_K_M.gguf",
    "gemma": "gemma-4-E4B_q4_0-it.gguf",
    "bielik": "Bielik-4.5B-v3.0-Instruct.Q8_0.gguf",
}


def open_read_only(path: Path) -> Session:
    address = f"file:{path.resolve().as_posix()}?mode=ro"
    engine = create_engine("sqlite://", creator=lambda: sqlite3.connect(address, uri=True))
    return Session(engine)


def read_catalog(session: Session, user_id: str) -> Catalog:
    names: dict[str, list[str]] = {}
    rows = session.execute(
        select(Exercise.canonical_name, ExerciseAlias.name).join(
            ExerciseAlias, ExerciseAlias.exercise_id == Exercise.id
        )
    )
    for name, other in rows:
        names.setdefault(name, []).append(other)
    logged = session.scalars(
        select(Exercise.canonical_name)
        .join(WorkoutExercise, WorkoutExercise.exercise_id == Exercise.id)
        .join(Workout, Workout.id == WorkoutExercise.workout_id)
        .where(Workout.user_id == user_id, Workout.status == WorkoutStatus.COMPLETED)
        .distinct()
    )
    return Catalog(names, logged)


def memory_of(process: int) -> dict[str, float | None]:
    """What the model server holds, in GB: in the graphics card and in the computer's memory."""
    script = (
        "$g = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory |"
        f" Where-Object Name -like 'pid_{process}_*' | Measure-Object DedicatedUsage -Sum;"
        f" '{{0}} {{1}}' -f $g.Sum, (Get-Process -Id {process}).WorkingSet64"
    )
    try:
        done = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            timeout=60,
        )
        card, computer = (round(int(value) / 1024**3, 2) for value in done.stdout.split())
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {"card_gb": None, "computer_gb": None}
    return {"card_gb": card, "computer_gb": computer}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("questions", type=Path)
    parser.add_argument("candidates", nargs="+", choices=["rules", *MODELS])
    parser.add_argument("--demo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sha256")
    options = parser.parse_args()

    digest = hashlib.sha256(options.questions.read_bytes()).hexdigest()
    if options.sha256 and digest != options.sha256:
        sys.exit(f"The questions are not the ones that were announced: {digest}.")
    questions = read_questions(options.questions)
    result = {
        "opened": datetime.now(UTC).isoformat(timespec="seconds"),
        "questions": digest,
        "candidates": {},
    }
    with open_read_only(options.demo) as session:
        user_id = session.scalars(select(User.id)).one()
        catalog = read_catalog(session, user_id)
        answers = Answers(session, Settings(_env_file=None), user_id, TODAY)
        for name in options.candidates:
            model = name in MODELS
            server = (
                Server(
                    FILES / "llama" / "llama-server.exe",
                    FILES / "models" / MODELS[name],
                    FILES / f"{name}.log",
                )
                if model
                else nullcontext()
            )
            with server as running:
                candidate = LocalModel(name, catalog) if model else Rules(catalog)
                # The instruction is read once after the start, as it would be in use.
                candidate.understand("test", TODAY)
                rows = []
                for question in questions:
                    begun = time.perf_counter()
                    asked = candidate.understand(question.text, TODAY)
                    try:
                        answer = answers.answer(asked)
                    except Exception as error:  # The run goes on, and the fault is seen in it.
                        answer = Answer([f"FAULT {type(error).__name__}: {error}"])
                    seconds = time.perf_counter() - begun
                    outcome = asked.as_dict()
                    rows.append(
                        {
                            "id": question.id,
                            "question": question.text,
                            "outcome": outcome,
                            "expect": list(question.expect),
                            "verdict": verdict(question, outcome),
                            "seconds": round(seconds, 3),
                            "answer": answer.text,
                            "link": answer.link,
                        }
                    )
                found = measures(questions, rows)
                if model:
                    found["failures"] = candidate.failures
                    found["seconds_to_load"] = round(running.seconds_to_load, 1)
                    found["memory"] = memory_of(running.process.pid)
                result["candidates"][name] = {"measures": found, "rows": rows}
                # After each candidate, so that a later fault loses nothing.
                options.out.write_text(
                    json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
                )
                print(
                    name,
                    {
                        key: found[key]
                        for key in (
                            "right",
                            "wrong_answers",
                            "right_refusals",
                            "median_seconds",
                            "slowest_seconds",
                            "meets",
                        )
                    },
                    flush=True,
                )


if __name__ == "__main__":
    main()
