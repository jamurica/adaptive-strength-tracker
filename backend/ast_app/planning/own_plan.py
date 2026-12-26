"""An own training plan: its modules, their order and what comes next (``ast-own-plan-v1``).

A plan names the exercises, and AST fills in what it leaves open. Which module a workout was and
which one is next is worked out from the workouts on every request, so a workout that is deleted,
moved to another day or entered later never leaves a wrong place behind (DECISIONS 093).
"""

from collections.abc import Sequence


def one_round(order: Sequence[str]) -> tuple[str, ...]:
    """The order without a repeated round: A, B, A, B is A, B, and A, B, A, C stays."""
    for length in range(1, len(order)):
        if len(order) % length == 0 and list(order) == list(order[:length]) * (
            len(order) // length
        ):
            return tuple(order[:length])
    return tuple(order)
