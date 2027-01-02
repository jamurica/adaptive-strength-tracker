"""The suite in parts, for several processes at the same time (``pytest --part 1/3``).

Every file belongs to exactly one part, whatever the number of parts is, so nothing is left out and
nothing runs twice. The seconds only balance the parts. A file that is not listed counts as a quick
one: its part becomes a little longer, and that is all.
"""

import argparse
from collections.abc import Iterable, Mapping

# Measured on one computer. A new file needs an entry only when it is slow.
SECONDS: Mapping[str, float] = {
    "test_plan_preview_replay.py": 100,
    "test_plan_preview_templates.py": 100,
    "test_own_plan_pace.py": 78,
    "test_owner_scoping.py": 74,
    "test_profiles.py": 68,
    "test_own_plan_hints.py": 58,
    "test_own_plan_targets.py": 53,
    "test_plan_preview.py": 60,
    "test_plan_preview_by_hand.py": 40,
    "test_data_file.py": 50,
    "test_planning_api.py": 45,
    "test_own_plan_proposals.py": 38,
    "test_notebook_import_api.py": 37,
    "test_online_demo.py": 20,
    "test_planning.py": 31,
    "test_goals_api.py": 29,
    "test_lighter_weeks_api.py": 25,
    "test_transfer.py": 25,
    "test_offsite_backup.py": 24,
    "test_profile_replay.py": 23,
    "test_workouts.py": 22,
    "test_own_plans_api.py": 22,
    "test_strength_api.py": 17,
    "test_server_lifecycle.py": 16,
    "test_larger_catalog.py": 16,
    "test_training_api.py": 16,
    "test_progression_api.py": 14,
    "test_own_plan_workouts_api.py": 13,
    "test_hosted_mode.py": 13,
    "test_muscles.py": 13,
    "test_seed_demo.py": 13,
    "test_user_settings.py": 11,
    "test_year_simulation.py": 40,
    "test_planning_replay.py": 10,
}
QUICK = 3.0


def part_of(text: str) -> tuple[int, int]:
    """``2/3`` is the second of three parts."""
    number, _, parts = text.partition("/")
    if not (number.isdecimal() and parts.isdecimal() and 1 <= int(number) <= int(parts)):
        raise argparse.ArgumentTypeError(f"{text!r} is not a part such as 1/3.")
    return int(number), int(parts)


def split(files: Iterable[str], parts: int, seconds: Mapping[str, float] = SECONDS) -> list[set]:
    """The files of each part: the slowest first, each to the part with the least work so far."""
    found: list[set[str]] = [set() for _ in range(parts)]
    work = [0.0] * parts
    for name in sorted(set(files), key=lambda name: (-seconds.get(name, QUICK), name)):
        least = work.index(min(work))
        found[least].add(name)
        work[least] += seconds.get(name, QUICK)
    return found
