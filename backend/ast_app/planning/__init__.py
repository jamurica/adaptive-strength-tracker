"""Pure next-workout proposals (rules ``ast-plan-v4``, plan V0.5).

Like ``ast_app.analytics``, this package imports only the standard library, ``ast_app.domain`` and
``ast_app.analytics``. It never imports FastAPI, Pydantic, SQLAlchemy or other application modules,
which a test enforces. The rules are heuristics for spreading logged training over the body. Nothing
here is medical advice, a recovery time or a probability.
"""

from ast_app.planning.candidates import (
    Blocked,
    Candidate,
    CatalogExercise,
    Gym,
    Source,
)
from ast_app.planning.config import (
    DEFAULT_PLAN_CONFIG,
    FREE,
    Area,
    Place,
    PlanConfig,
    starter_id,
)
from ast_app.planning.outcomes import (
    ItemOutcome,
    PlannedExercise,
    WorkoutOutcome,
    workout_outcome,
)
from ast_app.planning.proposal import (
    Change,
    ItemChange,
    PlanInputs,
    ProposalBasis,
    ProposalItem,
    Regeneration,
    WorkoutProposal,
    aims_above_range,
    build_proposal,
    compare_proposals,
    needs_own_load,
    prepare,
    proposal_basis,
    propose_workout,
    regeneration_reasons,
    reweighted,
    selection_problem,
    swap_exercise,
)
from ast_app.planning.regions import (
    RegionMap,
    RegionState,
    WorkoutSize,
    counted_sets,
    typical_size,
)
from ast_app.planning.selection import Problem, Requirement, resolve_places, select
from ast_app.planning.substitutes import Substitute, muscle_similarity

__all__ = [
    "DEFAULT_PLAN_CONFIG",
    "FREE",
    "Area",
    "Blocked",
    "Candidate",
    "CatalogExercise",
    "Change",
    "Gym",
    "ItemChange",
    "ItemOutcome",
    "Place",
    "PlannedExercise",
    "PlanConfig",
    "PlanInputs",
    "Problem",
    "ProposalBasis",
    "ProposalItem",
    "Regeneration",
    "RegionMap",
    "RegionState",
    "Requirement",
    "Source",
    "Substitute",
    "WorkoutOutcome",
    "WorkoutProposal",
    "WorkoutSize",
    "aims_above_range",
    "build_proposal",
    "compare_proposals",
    "counted_sets",
    "muscle_similarity",
    "needs_own_load",
    "prepare",
    "proposal_basis",
    "propose_workout",
    "regeneration_reasons",
    "resolve_places",
    "reweighted",
    "select",
    "selection_problem",
    "starter_id",
    "swap_exercise",
    "typical_size",
    "workout_outcome",
]
