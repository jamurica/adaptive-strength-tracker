"""Pure parser of the notebook notation, shared by quick entry and the notebook import.

The package depends only on the standard library and ``ast_app.domain``. The user guide is
``docs/NOTEBOOK_NOTATION.md``; every example in it is also a test.
"""

from ast_app.notation.cardio import CardioLine, CardioQuestion, Reading, likely
from ast_app.notation.document import (
    DEFAULT_TITLE,
    NotebookCardio,
    NotebookDocument,
    NotebookExercise,
    NotebookWorkout,
    date_line,
    exercise_sets,
    parse_notebook,
    superset_notes,
)
from ast_app.notation.issues import CONVENTION_DEPENDENT, Issue, IssueCode, Severity
from ast_app.notation.readiness import Readiness
from ast_app.notation.sets import ParsedSet, SetParse, parse_sets

__all__ = [
    "CONVENTION_DEPENDENT",
    "CardioLine",
    "CardioQuestion",
    "DEFAULT_TITLE",
    "Issue",
    "IssueCode",
    "NotebookCardio",
    "NotebookDocument",
    "NotebookExercise",
    "NotebookWorkout",
    "ParsedSet",
    "Readiness",
    "Reading",
    "SetParse",
    "Severity",
    "date_line",
    "exercise_sets",
    "likely",
    "parse_notebook",
    "parse_sets",
    "superset_notes",
]
