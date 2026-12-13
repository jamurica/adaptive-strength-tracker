"""Pure strength analytics: observations in, typed results out.

This package imports only the standard library and ``ast_app.domain`` (plain enums). It never
imports FastAPI, Pydantic, SQLAlchemy or other application modules, which a test enforces.
"""

from ast_app.analytics.estimation import E1RMEstimate, SetStrength, brzycki, epley, estimate_e1rm
from ast_app.analytics.model import DEFAULT_MODEL, Confidence, ModelConfig
from ast_app.analytics.observations import (
    NO_BODY_MASS,
    WHOLE_SET_EXCLUSIONS,
    BodyMassMeasurement,
    BodyMassSeries,
    ComparisonKey,
    Exclusion,
    LoadBasis,
    SetLoad,
    SetObservation,
    set_load,
)
from ast_app.analytics.records import (
    Analysis,
    GroupAnalysis,
    PersonalRecord,
    PreviousResult,
    RecordEvidence,
    RecordKind,
    RecordMetric,
    analyze,
)

__all__ = [
    "DEFAULT_MODEL",
    "NO_BODY_MASS",
    "WHOLE_SET_EXCLUSIONS",
    "Analysis",
    "BodyMassMeasurement",
    "BodyMassSeries",
    "ComparisonKey",
    "Confidence",
    "E1RMEstimate",
    "Exclusion",
    "GroupAnalysis",
    "LoadBasis",
    "ModelConfig",
    "PersonalRecord",
    "PreviousResult",
    "RecordEvidence",
    "RecordKind",
    "RecordMetric",
    "SetLoad",
    "SetObservation",
    "SetStrength",
    "analyze",
    "brzycki",
    "epley",
    "estimate_e1rm",
    "set_load",
]
