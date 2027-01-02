"""Notebook import: a preview and an import of pasted notebook text (V0.3.1, DECISIONS 056–057).

Both endpoints take the same body: the text, the context year, today's date and the choices the
user made in the preview. Both read the text again, so the preview is never trusted as input. The
preview writes nothing; the import writes the pending exercises, the workouts and the remembered
names in one transaction, or nothing when a blocking issue or an unresolved name remains.

Names are matched in this order: the owner's personal alias, then an exact catalog name or alias,
then catalog candidates (uncertain, to be confirmed), else unrecognized. Mechanical ratios are
never applied: a recorded load stays the number written in the notebook.

The gym of a workout is chosen for it, or named on its date line, or chosen for the whole text. It
only helps to find the equipment and is not stored. Equipment is suggested by the rule of
``ast_app.equipment``: the only device used for the exercise at that gym, when that goes on with a
comparison group. Several devices are a question that blocks the import until it is answered.

Cardio stands beside the workouts, with ticks and values of its own (DECISIONS 118). So a day whose
workout is stored already can get only its cardio, and the workouts keep their indexes.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from typing import Annotated, Literal, NamedTuple, Self
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, StringConstraints, ValidationError, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ast_app import cardio, catalog, workouts
from ast_app.analytics.progression import WORKING_TYPES
from ast_app.database import get_session
from ast_app.domain import (
    CardioKind,
    Execution,
    ExerciseStatus,
    LoadingConvention,
    SetStatus,
    WorkoutStatus,
    normalize_name,
    personal_name_key,
)
from ast_app.equipment import (
    UsedEquipment,
    equipment_history,
    find_equipment,
    usual_loading,
)
from ast_app.identity import CurrentUserId
from ast_app.models import CardioEntry, Equipment, Exercise, Gym, UserExerciseAlias, Workout
from ast_app.notation import (
    CONVENTION_DEPENDENT,
    DEFAULT_TITLE,
    CardioQuestion,
    Issue,
    IssueCode,
    NotebookCardio,
    NotebookDocument,
    NotebookExercise,
    NotebookWorkout,
    ParsedSet,
    Readiness,
    Severity,
    date_line,
    exercise_sets,
    likely,
    parse_notebook,
    superset_notes,
)
from ast_app.notation_api import IssueRead, ParsedSetRead, issue_read, set_read
from ast_app.schemas import (
    NAME_MAX_LENGTH,
    NOTE_MAX_LENGTH,
    APIModel,
    CalendarDate,
    Name,
    ReadinessInput,
    WorkoutExerciseInput,
    WorkoutInput,
    WorkoutSetInput,
)
from ast_app.starter_catalog import later_names

router = APIRouter(prefix="/notebook", tags=["Notebook import"])
DatabaseSession = Annotated[Session, Depends(get_session)]

TEXT_MAX_LENGTH = 200_000
CANDIDATES = 3
# Suggestions by the names that version 2 of the catalog added, after the others.
LATER_CANDIDATES = 2
# A catalog exercise found only by similarity, not by a shared word or prefix, must score at
# least this (rapidfuzz WRatio, 0–100) to be offered as a candidate.
FUZZY_CANDIDATE_SCORE = 80
DATE_ISSUES = frozenset({IssueCode.FUTURE_DATE, IssueCode.INVALID_DATE})
FIRST_YEAR = 1900
NOT_IMPORTABLE = "Resolve the errors, names and equipment in the preview before importing."
NOTHING_INCLUDED = "Nothing is included: tick at least one workout or cardio entry to import it."
IMPORT_NOTE = "Imported from a notebook."

NotebookText = Annotated[str, StringConstraints(max_length=TEXT_MAX_LENGTH)]
NotebookName = Annotated[str, StringConstraints(max_length=NAME_MAX_LENGTH)]
GymText = Annotated[str, StringConstraints(max_length=NOTE_MAX_LENGTH)]
Match = Literal["personal_alias", "catalog", "uncertain", "unrecognized"]
Duplicate = Literal["existing", "paste"]


# Request ---------------------------------------------------------------------------------------


class NameChoice(APIModel):
    """The exercise for a notebook name, a new provisional exercise, and whether to remember it."""

    name: NotebookName
    exercise_id: UUID | None = None
    new: bool = False
    remember: bool = False

    @model_validator(mode="after")
    def one_choice(self) -> Self:
        if self.new and self.exercise_id is not None:
            raise ValueError("Choose an exercise or a new exercise, not both.")
        return self


class EquipmentChoice(APIModel):
    """Equipment and convention for one notebook name at one gym. Omitted fields keep defaults.

    ``equipment_id`` given as null means no equipment; left out, it keeps the suggestion.
    """

    name: NotebookName
    gym: GymText | None = None
    equipment_id: UUID | None = None
    loading_convention: LoadingConvention | None = None
    execution: Execution | None = None


class WorkoutChoice(APIModel):
    index: Annotated[int, Field(strict=True, ge=0)]
    performed_on: CalendarDate | None = None
    title: Name | None = None
    include: bool | None = None
    # Given, also as null for no gym, it replaces what the date line and the whole text say.
    gym_id: UUID | None = None


class CardioChoice(APIModel):
    """The values of one cardio line. Omitted fields keep what was read.

    A time or a distance given here, also as null, answers the question of the line.
    """

    index: Annotated[int, Field(strict=True, ge=0)]
    include: bool | None = None
    performed_on: CalendarDate | None = None
    kind: CardioKind | None = None
    duration_s: cardio.DurationS | None = None
    distance_m: cardio.DistanceM | None = None


class NotebookInput(APIModel):
    text: NotebookText
    year: Annotated[int, Field(strict=True, ge=FIRST_YEAR, le=2100)]
    today: CalendarDate | None = None
    # The gym of every workout whose date line names none.
    gym_id: UUID | None = None
    names: list[NameChoice] = Field(default_factory=list)
    equipment: list[EquipmentChoice] = Field(default_factory=list)
    workouts: list[WorkoutChoice] = Field(default_factory=list)
    cardio: list[CardioChoice] = Field(default_factory=list)


# Response --------------------------------------------------------------------------------------


class CandidateRead(APIModel):
    id: UUID
    name: str
    status: Literal["active", "pending"]


class NameRead(APIModel):
    key: str
    name: str
    match: Match
    matched_exercise_id: UUID | None
    matched_exercise_name: str | None
    exercise_id: UUID | None
    exercise_name: str | None
    new: bool
    remember: bool
    resolved: bool
    candidates: list[CandidateRead]
    exercises: int


class UsedEquipmentRead(APIModel):
    id: UUID
    name: str
    last_used_on: date


class EquipmentGroupRead(APIModel):
    name: str
    key: str
    gym: str | None
    gym_id: UUID | None
    exercise_id: UUID | None
    equipment_id: UUID | None
    equipment_name: str | None
    loading_convention: LoadingConvention
    execution: Execution
    suggested: bool
    # Several devices were used at this gym, so the user has to say which one it was.
    ask: bool
    used: list[UsedEquipmentRead]


class ExercisePreview(APIModel):
    line: int
    original_name: str
    key: str
    exercise_id: UUID | None
    exercise_name: str | None
    equipment_id: UUID | None
    equipment_name: str | None
    loading_convention: LoadingConvention
    execution: Execution
    notes: str | None
    drop_set: bool
    superset: int | None
    sets: list[ParsedSetRead]
    issues: list[IssueRead]


class WorkoutPreview(APIModel):
    index: int
    line: int
    written_on: date | None
    performed_on: date | None
    title: str
    default_title: str
    # The gym that equipment is suggested for: its name, and its ID when it is a known gym.
    gym: str | None
    gym_id: UUID | None
    # What the date line says after the date, a gym or something else.
    written_gym: str | None
    include: bool
    duplicate: Duplicate | None
    # The owner's stored workouts on this date, when this one is not a duplicate of one of them.
    same_date: int
    # Sleep, energy and soreness from the readiness line, or null when none was read.
    readiness: ReadinessInput | None
    exercises: list[ExercisePreview]
    issues: list[IssueRead]


class CardioReading(APIModel):
    duration_s: int | None
    distance_m: int | None
    pace: cardio.PaceRead | None


class CardioPreview(APIModel):
    index: int
    line: int
    text: str
    performed_on: date | None
    kind: CardioKind | None
    duration_s: int | None
    distance_m: int | None
    pace: cardio.PaceRead | None
    note: str | None
    include: bool
    duplicate: Duplicate | None
    # What has to be decided before the entry can be imported, with the readings where there are two.
    question: CardioQuestion | None
    readings: list[CardioReading]
    issues: list[IssueRead]


class SummaryRead(APIModel):
    workouts: int
    included: int
    exercises: int
    sets: int
    errors: int
    warnings: int
    unresolved_names: int
    equipment_questions: int
    # Included workouts on a date that already has another workout.
    same_date: int
    cardio: int
    cardio_included: int
    cardio_questions: int


class NotebookPreview(APIModel):
    workouts: list[WorkoutPreview]
    cardio: list[CardioPreview]
    names: list[NameRead]
    equipment: list[EquipmentGroupRead]
    issues: list[IssueRead]
    # The year before, when it would bring a date after today back into the past. Only an offer.
    suggested_year: int | None
    summary: SummaryRead
    can_import: bool


class NotebookImportResult(APIModel):
    workouts: int
    skipped: int
    exercises: int
    sets: int
    new_exercises: int
    remembered_names: int
    # Imported working sets without an RIR, for a remark that blocks nothing.
    working_sets_without_rir: int
    workout_ids: list[UUID]
    cardio: int
    cardio_skipped: int


# Plan ------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class WorkoutGym:
    """The gym of a workout. A name on the date line can be unknown, or no gym at all."""

    name: str | None = None
    known: Gym | None = None

    @property
    def id(self) -> str | None:
        return self.known.id if self.known is not None else None


@dataclass
class NamePlan:
    key: str
    name: str
    match: Match
    matched: Exercise | None
    chosen: Exercise | None
    new: bool
    remember: bool
    personal: UserExerciseAlias | None
    candidates: list[Exercise]
    exercises: int = 0

    @property
    def resolved(self) -> bool:
        return self.chosen is not None or self.new

    @property
    def display_name(self) -> str:
        return self.chosen.canonical_name if self.chosen is not None else self.name


@dataclass
class GroupPlan:
    name: str
    key: str
    gym: WorkoutGym
    exercise: Exercise | None
    equipment: Equipment | None
    loading_convention: LoadingConvention
    execution: Execution
    suggested: bool
    ask: bool
    used: list[UsedEquipment]


@dataclass
class ExercisePlan:
    source: NotebookExercise
    name: NamePlan
    group: GroupPlan
    sets: tuple[ParsedSet, ...]
    issues: tuple[Issue, ...]
    notes: str | None = None

    @property
    def has_errors(self) -> bool:
        return any(issue.severity == Severity.ERROR for issue in self.issues)


@dataclass
class WorkoutPlan:
    index: int
    source: NotebookWorkout
    gym: WorkoutGym
    performed_on: date | None
    title: str
    include: bool = True
    duplicate: Duplicate | None = None
    same_date: int = 0
    exercises: list[ExercisePlan] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)

    @property
    def errors(self) -> list[Issue]:
        found = [issue for issue in self.issues if issue.severity == Severity.ERROR]
        found += [
            issue
            for exercise in self.exercises
            for issue in exercise.issues
            if issue.severity == Severity.ERROR
        ]
        return found


@dataclass
class CardioPlan:
    index: int
    source: NotebookCardio
    text: str
    performed_on: date | None
    kind: CardioKind | None
    duration_s: int | None
    distance_m: int | None
    question: CardioQuestion | None
    issues: list[Issue]
    include: bool = True
    duplicate: Duplicate | None = None

    @property
    def content(self) -> cardio.CardioContent | None:
        if self.performed_on is None:
            return None
        settled = self.question is None
        return cardio.CardioContent(
            self.performed_on,
            self.text,
            self.kind,
            self.duration_s if settled else None,
            self.distance_m if settled else None,
        )


@dataclass
class Plan:
    workouts: list[WorkoutPlan]
    cardio: list[CardioPlan]
    names: dict[str, NamePlan]
    groups: dict[tuple[str, str], GroupPlan]
    issues: list[Issue]
    suggested_year: int | None

    @property
    def included(self) -> list[WorkoutPlan]:
        return [workout for workout in self.workouts if workout.include]

    @property
    def included_cardio(self) -> list[CardioPlan]:
        return [entry for entry in self.cardio if entry.include]

    def cardio_questions(self) -> int:
        return sum(entry.question is not None for entry in self.included_cardio)

    def blocking(self) -> list[Issue]:
        found = [issue for issue in self.issues if issue.severity == Severity.ERROR]
        for workout in self.included:
            found += workout.errors
            if workout.performed_on is None and not workout.errors:
                found.append(Issue(IssueCode.INVALID_DATE, 0, 0, "", line=workout.source.line))
        for entry in self.included_cardio:
            found += entry.issues
        return found

    def unresolved(self) -> list[NamePlan]:
        keys = {exercise.name.key for workout in self.included for exercise in workout.exercises}
        return [self.names[key] for key in sorted(keys) if not self.names[key].resolved]

    def questions(self) -> set[tuple[str, str]]:
        return {
            (exercise.group.key, gym_key(exercise.group.gym.name))
            for workout in self.included
            for exercise in workout.exercises
            if exercise.group.ask
        }

    @property
    def can_import(self) -> bool:
        return (
            bool(self.included or self.included_cardio)
            and not self.blocking()
            and not self.cardio_questions()
            and not self.unresolved()
            and not self.questions()
        )


def name_key(exercise: NotebookExercise) -> str:
    return personal_name_key(exercise.match_name) or personal_name_key(exercise.name)


def gym_key(gym: str | None) -> str:
    return normalize_name(gym) if gym else ""


def workout_spans(text: str, sources: list[NotebookWorkout]) -> list[tuple[int, int]]:
    """Lines of each workout: its date line up to the next date line, as the parser reads them."""
    boundaries = [
        number for number, line in enumerate(text.splitlines(), start=1) if date_line(line.strip())
    ]
    spans = []
    for source in sources:
        following = [number for number in boundaries if number > source.line]
        spans.append((source.line, (following[0] if following else 1 << 30)))
    return spans


class NamedExercise(NamedTuple):
    """The names of an exercise, prepared once for all the names of a text."""

    exercise: Exercise
    names: frozenset[str]
    # Those that version 2 of the starter catalog added, with folded letters.
    later_names: frozenset[str]


def named_exercises(session: Session) -> list[NamedExercise]:
    """The active and pending exercises by name."""
    added = later_names()
    exercises = session.scalars(
        select(Exercise)
        .where(Exercise.status != ExerciseStatus.MERGED)
        .options(selectinload(Exercise.aliases))
    )
    named = []
    for exercise in sorted(exercises, key=lambda item: item.canonical_name.casefold()):
        names = frozenset(alias.normalized_name for alias in exercise.aliases)
        later = names & added.get(exercise.id, frozenset())
        named.append(
            NamedExercise(exercise, names - later, frozenset(map(personal_name_key, later)))
        )
    return named


def chosen_exercise(session: Session, exercise_id: UUID) -> Exercise:
    exercise = catalog.resolve_exercise(session, exercise_id)
    if exercise is None:
        raise HTTPException(404, "Exercise not found.")
    return exercise


def catalog_exact(session: Session, spelling: str, key: str) -> Exercise | None:
    """An exact catalog name or alias, as written or with the folded letters of ``key``."""
    return catalog.find_exact_exercise(session, spelling) or catalog.find_exact_exercise(
        session, key
    )


def strong_candidate(rank: tuple[int, float]) -> bool:
    """A shared word or prefix, or a fuzzy score of at least ``FUZZY_CANDIDATE_SCORE``."""
    level, score = rank
    return level > 0 or score >= FUZZY_CANDIDATE_SCORE


def best_candidates(
    exercises: Iterable[tuple[Exercise, frozenset[str]]], key: str
) -> list[tuple[tuple[int, float], Exercise]]:
    """The exercises with a name that fits, best first, in the given order when equal."""
    ranked = [
        (rank, exercise)
        for exercise, names in exercises
        if strong_candidate(
            rank := catalog.name_rank(names, key, similar_from=FUZZY_CANDIDATE_SCORE)
        )
    ]
    ranked.sort(key=lambda item: item[0], reverse=True)
    return ranked


def find_candidates(
    exercises: Sequence[NamedExercise], key: str
) -> tuple[Exercise | None, list[Exercise]]:
    """The exercise of a Polish name written without its letters, else suggestions.

    First the same ones in the same order as before version 2 of the catalog. Then up to
    ``LATER_CANDIDATES`` that its names fit at least as well, so a new exercise is offered and never
    takes the place of an old one.
    """
    later = best_candidates(((item.exercise, item.later_names) for item in exercises), key)
    if later and later[0][0] == catalog.EXACT:
        return later[0][1], []
    first = best_candidates(((item.exercise, item.names) for item in exercises), key)[:CANDIDATES]
    found = [exercise for _rank, exercise in first]
    more = [
        exercise
        for rank, exercise in later
        if exercise not in found and (not first or rank >= first[0][0])
    ]
    return None, found + more[:LATER_CANDIDATES]


def plan_names(
    session: Session,
    sources: Iterable[NotebookExercise],
    choices: list[NameChoice],
    *,
    user_id: str,
) -> dict[str, NamePlan]:
    spellings: dict[str, str] = {}
    counts: dict[str, int] = {}
    for source in sources:
        key = name_key(source)
        spellings.setdefault(key, source.match_name or source.name)
        counts[key] = counts.get(key, 0) + 1
    plans = match_names(session, spellings, choices, user_id=user_id)
    for key, count in counts.items():
        plans[key].exercises = count
    return plans


def match_names(
    session: Session, spellings: dict[str, str], choices: list[NameChoice], *, user_id: str
) -> dict[str, NamePlan]:
    """The exercise of every name, by its key. The text of an own plan is read with it too."""
    by_key = {personal_name_key(choice.name): choice for choice in choices}
    personal = {
        alias.normalized_name: alias
        for alias in session.scalars(
            select(UserExerciseAlias).where(
                UserExerciseAlias.user_id == user_id,
                UserExerciseAlias.normalized_name.in_(list(spellings)),
            )
        )
    }
    exercises: list[NamedExercise] | None = None
    plans: dict[str, NamePlan] = {}
    for key, spelling in spellings.items():
        alias = personal.get(key)
        matched: Exercise | None = None
        match: Match
        candidates: list[Exercise] = []
        if alias is not None:
            matched = catalog.resolve_exercise(session, alias.exercise_id)
            match = "personal_alias"
        elif key and (exact := catalog_exact(session, spelling, key)) is not None:
            matched = catalog.resolve_exercise(session, exact.id)
            match = "catalog"
        else:
            if exercises is None:
                exercises = named_exercises(session)
            if key:
                matched, candidates = find_candidates(exercises, key)
            match = "catalog" if matched else "uncertain" if candidates else "unrecognized"
        choice = by_key.get(key)
        chosen = matched
        new = False
        if choice is not None and choice.exercise_id is not None:
            chosen = chosen_exercise(session, choice.exercise_id)
        elif choice is not None and choice.new:
            if match in ("personal_alias", "catalog"):
                raise HTTPException(422, "A recognized name cannot become a new exercise.")
            if not key:
                raise HTTPException(422, "A new exercise needs a name with a letter or number.")
            chosen, new = None, True
        plans[key] = NamePlan(
            key=key,
            name=spelling,
            match=match,
            matched=matched,
            chosen=chosen,
            new=new,
            remember=choice.remember if choice is not None else False,
            personal=alias,
            candidates=candidates,
        )
    return plans


def plan_gyms(
    session: Session,
    sources: list[NotebookWorkout],
    choices: dict[int, WorkoutChoice],
    default_id: UUID | None,
    *,
    user_id: str,
) -> list[WorkoutGym]:
    """The gym of each workout: chosen for it, else on its date line, else for the whole text."""
    gyms = list(session.scalars(select(Gym).where(Gym.user_id == user_id)))
    by_id = {gym.id: gym for gym in gyms}
    by_name = {gym.normalized_name: gym for gym in gyms}

    def chosen(gym_id: UUID | None) -> WorkoutGym:
        if gym_id is None:
            return WorkoutGym()
        gym = by_id.get(str(gym_id))
        if gym is None:
            raise HTTPException(404, "Gym not found.")
        return WorkoutGym(gym.name, gym)

    def written(name: str) -> WorkoutGym:
        gym = by_name.get(gym_key(name))
        return WorkoutGym(name) if gym is None else WorkoutGym(gym.name, gym)

    default = chosen(default_id)
    result = []
    for index, source in enumerate(sources):
        choice = choices.get(index)
        if choice is not None and "gym_id" in choice.model_fields_set:
            result.append(chosen(choice.gym_id))
        elif source.gym:
            result.append(written(source.gym))
        else:
            result.append(default)
    return result


def plan_groups(
    session: Session,
    pairs: list[tuple[NotebookExercise, WorkoutGym]],
    names: dict[str, NamePlan],
    choices: list[EquipmentChoice],
    *,
    user_id: str,
) -> dict[tuple[str, str], GroupPlan]:
    by_key = {(personal_name_key(choice.name), gym_key(choice.gym)): choice for choice in choices}
    exercise_ids = {plan.chosen.id for plan in names.values() if plan.chosen is not None}
    history = equipment_history(session, user_id=user_id, exercise_ids=exercise_ids)
    groups: dict[tuple[str, str], GroupPlan] = {}
    for source, gym in pairs:
        key = (name_key(source), gym_key(gym.name))
        if key in groups:
            continue
        name = names[key[0]]
        exercise = name.chosen
        choice = by_key.get(key)
        suggested = True
        used = history.used_at(exercise.id, gym.id) if exercise else []
        device = history.suggestion(exercise, gym.id) if exercise else None
        ask = len(used) > 1
        if choice is not None and "equipment_id" in choice.model_fields_set:
            suggested = ask = False
            device = None
            if choice.equipment_id is not None:
                device = find_equipment(session, choice.equipment_id, user_id=user_id)
                if device is None:
                    raise HTTPException(404, "Equipment not found.")
        convention, execution = usual_loading(exercise, device)
        if choice is not None and choice.loading_convention is not None:
            convention, suggested = choice.loading_convention, False
        if choice is not None and choice.execution is not None:
            execution, suggested = choice.execution, False
        groups[key] = GroupPlan(
            name=name.name,
            key=key[0],
            gym=gym,
            exercise=exercise,
            equipment=device,
            loading_convention=convention,
            execution=execution,
            suggested=suggested,
            ask=ask,
            used=used,
        )
    return groups


def fingerprint(entries: Iterable[tuple[str, float | None, int]]) -> tuple:
    return tuple(
        sorted(
            (exercise, -1.0 if weight is None else round(weight, 3), reps)
            for exercise, weight, reps in entries
        )
    )


def stored_fingerprints(
    session: Session, days: set[date], *, user_id: str
) -> dict[date, list[tuple[str, tuple]]]:
    """The identity and fingerprint of each of the owner's stored workouts on the given days."""
    if not days:
        return {}
    stored = session.scalars(
        select(Workout)
        .where(Workout.user_id == user_id, Workout.performed_on.in_(days))
        .options(*workouts.WORKOUT_RELATIONS)
    )
    result: dict[date, list[tuple[str, tuple]]] = {}
    for workout in stored:
        content = fingerprint(
            (entry.exercise_id, item.weight_kg, item.repetitions)
            for entry in workout.exercises
            for item in entry.sets
            if item.status != SetStatus.PLANNED
        )
        result.setdefault(workout.performed_on, []).append((workout.id, content))
    return result


def workout_fingerprint(workout: WorkoutPlan) -> tuple | None:
    """Comparable sets of a workout, or None when a name or a set is not settled yet."""
    entries = []
    for exercise in workout.exercises:
        if not exercise.name.resolved or exercise.has_errors:
            return None
        identity = exercise.name.chosen.id if exercise.name.chosen else f"new:{exercise.name.key}"
        entries += [(identity, item.weight_kg, item.repetitions) for item in exercise.sets]
    return fingerprint(entries) if entries else None


def mark_duplicates(
    session: Session, plans: list[WorkoutPlan], choices: dict[int, WorkoutChoice], *, user_id: str
) -> None:
    days = {plan.performed_on for plan in plans if plan.performed_on is not None}
    stored = {
        day: [content for _identity, content in found]
        for day, found in stored_fingerprints(session, days, user_id=user_id).items()
    }
    seen: set[tuple[date, tuple]] = set()
    for plan in plans:
        prints = workout_fingerprint(plan)
        on_date = stored.get(plan.performed_on, []) if plan.performed_on is not None else []
        if plan.performed_on is not None and prints is not None:
            if prints in on_date:
                plan.duplicate = "existing"
            elif (plan.performed_on, prints) in seen:
                plan.duplicate = "paste"
            seen.add((plan.performed_on, prints))
        if plan.duplicate != "existing":
            plan.same_date = len(on_date)
        choice = choices.get(plan.index)
        if choice is not None and choice.include is not None:
            plan.include = choice.include
        else:
            plan.include = plan.duplicate is None


def cardio_question(
    source: NotebookCardio,
    choice: CardioChoice | None,
    kind: CardioKind | None,
    duration_s: int | None,
    distance_m: int | None,
) -> CardioQuestion | None:
    """What is still open after the choice for the line."""
    question = source.read.question
    answered = choice is not None and {"duration_s", "distance_m"} & choice.model_fields_set
    if question == CardioQuestion.UNLIKELY_SPEED and kind is not None and kind != source.read.kind:
        # The speed can be an ordinary one of the kind that was chosen.
        question = None if likely(kind, duration_s, distance_m) else question
    if question not in (None, CardioQuestion.KIND_UNCLEAR) and not answered:
        return question
    if kind is None:
        return CardioQuestion.KIND_UNCLEAR
    if duration_s is None and distance_m is None:
        return CardioQuestion.NO_VALUES
    return None


def plan_cardio(
    session: Session,
    sources: list[NotebookCardio],
    choices: list[CardioChoice],
    workout_days: dict[int, date | None],
    *,
    today: date,
    user_id: str,
) -> list[CardioPlan]:
    """The cardio of the text. ``workout_days`` has the date of each workout by its date line."""
    by_index = {choice.index: choice for choice in choices}
    plans = []
    for index, source in enumerate(sources):
        choice = by_index.get(index)
        given = choice.model_fields_set if choice is not None else set()
        # A date corrected for the workout holds for the cardio of the same day.
        day = workout_days.get(source.day_line, source.performed_on)
        kind, duration, distance = (
            source.read.kind,
            source.read.duration_s,
            source.read.distance_m,
        )
        if choice is not None:
            day = choice.performed_on or day
            kind = choice.kind or kind
            duration = choice.duration_s if "duration_s" in given else duration
            distance = choice.distance_m if "distance_m" in given else distance
        issues = []
        if day is None:
            issues.append(date_issue(IssueCode.INVALID_DATE, source.day_line, ""))
        elif day > today:
            issues.append(date_issue(IssueCode.FUTURE_DATE, source.day_line, day.isoformat()))
        plans.append(
            CardioPlan(
                index=index,
                source=source,
                text=source.text[:NOTE_MAX_LENGTH],
                performed_on=day,
                kind=kind,
                duration_s=duration,
                distance_m=distance,
                question=cardio_question(source, choice, kind, duration, distance),
                issues=issues,
            )
        )
    contents = [plan.content for plan in plans]
    days = {content.performed_on for content in contents if content is not None}
    stored = cardio.stored_cardio(session, days, user_id=user_id)
    seen: dict[tuple[date, str | None], int] = {}
    for plan, same in zip(plans, cardio.find_same(contents, stored), strict=True):
        if same is not None:
            plan.duplicate = "existing"
        if plan.performed_on is not None:
            # Two equal lines below one date are two entries. A day pasted twice is not.
            key = plan.performed_on, cardio.text_key(plan.text)
            first = seen.setdefault(key, plan.source.day_line)
            if first != plan.source.day_line and plan.duplicate is None:
                plan.duplicate = "paste"
        choice = by_index.get(plan.index)
        if choice is not None and choice.include is not None:
            plan.include = choice.include
        else:
            plan.include = plan.duplicate is None
    return plans


def date_issue(code: IssueCode, line: int, token: str) -> Issue:
    return Issue(code, 0, len(token), token, line=line, column=1)


def build_plan(session: Session, payload: NotebookInput, *, user_id: str) -> Plan:
    today = payload.today or date.today()
    document = parse_notebook(payload.text, year=payload.year, today=today)
    choices = {choice.index: choice for choice in payload.workouts}
    spans = workout_spans(payload.text, document.workouts)
    gyms = plan_gyms(session, document.workouts, choices, payload.gym_id, user_id=user_id)
    pairs = [
        (source, gym)
        for workout, gym in zip(document.workouts, gyms, strict=True)
        for source in workout.exercises
    ]
    names = plan_names(session, (source for source, _ in pairs), payload.names, user_id=user_id)
    groups = plan_groups(session, pairs, names, payload.equipment, user_id=user_id)

    overridden = {
        document.workouts[index].line
        for index, choice in choices.items()
        if index < len(document.workouts) and choice.performed_on is not None
    }
    # The date of a day with only cardio is a question of its entries.
    cardio_days = {entry.day_line for entry in document.cardio} - {
        workout.line for workout in document.workouts
    }
    document_issues = [
        issue
        for issue in document.issues
        if not (issue.code in DATE_ISSUES and issue.line in overridden | cardio_days)
    ]
    plans: list[WorkoutPlan] = []
    for index, (source, gym) in enumerate(zip(document.workouts, gyms, strict=True)):
        choice = choices.get(index)
        performed_on = source.performed_on
        if choice is not None and choice.performed_on is not None:
            performed_on = choice.performed_on
            if performed_on > today:
                token = performed_on.isoformat()
                document_issues.append(date_issue(IssueCode.FUTURE_DATE, source.line, token))
        title = (choice.title if choice and choice.title else None) or default_title(source, gym)
        plan = WorkoutPlan(index, source, gym, performed_on, title)
        for exercise in source.exercises:
            name = names[name_key(exercise)]
            group = groups[(name.key, gym_key(gym.name))]
            parsed = exercise_sets(exercise, group.loading_convention)
            issues = parsed.issues
            if not name.resolved:
                # The convention follows the exercise chosen for the name, so these wait for it.
                issues = tuple(issue for issue in issues if issue.code not in CONVENTION_DEPENDENT)
            plan.exercises.append(ExercisePlan(exercise, name, group, parsed.sets, issues))
        notes = superset_notes(source.exercises, lambda item: names[name_key(item)].display_name)
        for exercise, note in zip(plan.exercises, notes, strict=True):
            exercise.notes = note
        plans.append(plan)

    outside: list[Issue] = []
    for issue in sorted(document_issues, key=lambda item: (item.line or 0, item.column or 0)):
        owner = next(
            (
                plan
                for plan, (start, end) in zip(plans, spans, strict=True)
                if issue.line is not None and start <= issue.line < end
            ),
            None,
        )
        (owner.issues if owner is not None else outside).append(issue)
    mark_duplicates(session, plans, choices, user_id=user_id)
    entries = plan_cardio(
        session,
        document.cardio,
        payload.cardio,
        {plan.source.line: plan.performed_on for plan in plans},
        today=today,
        user_id=user_id,
    )
    dated = {
        document.cardio[index].day_line
        for index, choice in {choice.index: choice for choice in payload.cardio}.items()
        if index < len(document.cardio) and choice.performed_on is not None
    }
    year = suggested_year(document, payload, today=today, decided=overridden | dated)
    return Plan(plans, entries, names, groups, outside, year)


def suggested_year(
    document: NotebookDocument, payload: NotebookInput, *, today: date, decided: set[int]
) -> int | None:
    """The year before, when a date written without a year is after today in this one, but not there.

    Notes of December are often typed in January. Nothing is changed here: the page only offers it.
    ``decided`` has the lines whose date the owner has already corrected.
    """
    late = {issue.line for issue in document.issues if issue.code == IssueCode.FUTURE_DATE}
    late -= decided
    before = payload.year - 1
    if not late or before < FIRST_YEAR:
        return None
    earlier = parse_notebook(payload.text, year=before, today=today)
    # A date with a year of its own stays after today, and February 29 may not exist there.
    still = {issue.line for issue in earlier.issues if issue.code in DATE_ISSUES}
    return before if late - still else None


def default_title(source: NotebookWorkout, gym: WorkoutGym) -> str:
    """What the date line names, else the chosen gym, else "Notebook workout" with the date."""
    named = source if source.gym else replace(source, gym=gym.name)
    return named.default_title[:NAME_MAX_LENGTH].strip() or DEFAULT_TITLE


# Responses -------------------------------------------------------------------------------------


def candidate_read(exercise: Exercise) -> CandidateRead:
    return CandidateRead(id=exercise.id, name=exercise.canonical_name, status=exercise.status)


def name_read(plan: NamePlan) -> NameRead:
    return NameRead(
        key=plan.key,
        name=plan.name,
        match=plan.match,
        matched_exercise_id=plan.matched.id if plan.matched else None,
        matched_exercise_name=plan.matched.canonical_name if plan.matched else None,
        exercise_id=plan.chosen.id if plan.chosen else None,
        exercise_name=plan.chosen.canonical_name if plan.chosen else None,
        new=plan.new,
        remember=plan.remember,
        resolved=plan.resolved,
        candidates=[candidate_read(exercise) for exercise in plan.candidates],
        exercises=plan.exercises,
    )


def group_read(group: GroupPlan) -> EquipmentGroupRead:
    return EquipmentGroupRead(
        name=group.name,
        key=group.key,
        gym=group.gym.name,
        gym_id=group.gym.id,
        exercise_id=group.exercise.id if group.exercise else None,
        equipment_id=group.equipment.id if group.equipment else None,
        equipment_name=group.equipment.name if group.equipment else None,
        loading_convention=group.loading_convention,
        execution=group.execution,
        suggested=group.suggested,
        ask=group.ask,
        used=[
            UsedEquipmentRead(
                id=item.equipment.id, name=item.equipment.name, last_used_on=item.last_used_on
            )
            for item in group.used
        ],
    )


def exercise_preview(plan: ExercisePlan) -> ExercisePreview:
    chosen = plan.name.chosen
    return ExercisePreview(
        line=plan.source.line,
        original_name=plan.source.name,
        key=plan.name.key,
        exercise_id=chosen.id if chosen else None,
        exercise_name=chosen.canonical_name if chosen else None,
        equipment_id=plan.group.equipment.id if plan.group.equipment else None,
        equipment_name=plan.group.equipment.name if plan.group.equipment else None,
        loading_convention=plan.group.loading_convention,
        execution=plan.group.execution,
        notes=plan.notes,
        drop_set=plan.source.drop_set,
        superset=plan.source.superset,
        sets=[] if plan.has_errors else [set_read(item) for item in plan.sets],
        issues=[issue_read(issue) for issue in plan.issues],
    )


def readiness_input(readiness: Readiness) -> ReadinessInput | None:
    if not readiness.recorded:
        return None
    return ReadinessInput(
        sleep_hours=readiness.sleep_hours, energy=readiness.energy, soreness=readiness.soreness
    )


def workout_preview(plan: WorkoutPlan) -> WorkoutPreview:
    return WorkoutPreview(
        index=plan.index,
        line=plan.source.line,
        written_on=plan.source.performed_on,
        performed_on=plan.performed_on,
        title=plan.title,
        default_title=default_title(plan.source, plan.gym),
        gym=plan.gym.name,
        gym_id=plan.gym.id,
        written_gym=plan.source.gym,
        include=plan.include,
        duplicate=plan.duplicate,
        same_date=plan.same_date,
        readiness=readiness_input(plan.source.readiness),
        exercises=[exercise_preview(exercise) for exercise in plan.exercises],
        issues=[issue_read(issue) for issue in plan.issues],
    )


def cardio_preview(plan: CardioPlan) -> CardioPreview:
    # The pace of the kind, or of another one while it is not known, only to compare readings.
    kind = plan.kind or CardioKind.OTHER
    settled = plan.question is None or plan.question == CardioQuestion.UNLIKELY_SPEED
    return CardioPreview(
        index=plan.index,
        line=plan.source.line,
        text=plan.text,
        performed_on=plan.performed_on,
        kind=plan.kind,
        duration_s=plan.duration_s,
        distance_m=plan.distance_m,
        pace=cardio.pace_read(kind, plan.duration_s, plan.distance_m) if settled else None,
        note=plan.source.read.note,
        include=plan.include,
        duplicate=plan.duplicate,
        question=plan.question,
        readings=[
            CardioReading(
                duration_s=item.duration_s,
                distance_m=item.distance_m,
                pace=cardio.pace_read(kind, item.duration_s, item.distance_m),
            )
            for item in (plan.source.read.readings if plan.question else ())
        ],
        issues=[issue_read(issue) for issue in plan.issues],
    )


def preview_response(plan: Plan) -> NotebookPreview:
    every_issue = [
        *plan.issues,
        *(issue for workout in plan.workouts for issue in workout.issues),
        *(
            issue
            for workout in plan.workouts
            for exercise in workout.exercises
            for issue in exercise.issues
        ),
    ]
    included = plan.included
    return NotebookPreview(
        workouts=[workout_preview(workout) for workout in plan.workouts],
        cardio=[cardio_preview(entry) for entry in plan.cardio],
        names=[name_read(name) for name in plan.names.values()],
        equipment=[group_read(group) for group in plan.groups.values()],
        issues=[issue_read(issue) for issue in plan.issues],
        suggested_year=plan.suggested_year,
        summary=SummaryRead(
            workouts=len(plan.workouts),
            included=len(included),
            exercises=sum(len(workout.exercises) for workout in included),
            sets=sum(len(item.sets) for workout in included for item in workout.exercises),
            errors=len(plan.blocking()),
            warnings=sum(issue.severity == Severity.WARNING for issue in every_issue),
            unresolved_names=len(plan.unresolved()),
            equipment_questions=len(plan.questions()),
            same_date=sum(workout.same_date > 0 for workout in included),
            cardio=len(plan.cardio),
            cardio_included=len(plan.included_cardio),
            cardio_questions=plan.cardio_questions(),
        ),
        can_import=plan.can_import,
    )


# Import ----------------------------------------------------------------------------------------


def workout_input(plan: WorkoutPlan, new_ids: dict[str, str]) -> WorkoutInput:
    assert plan.performed_on is not None
    exercises = []
    for exercise in plan.exercises:
        name = exercise.name
        exercise_id = name.chosen.id if name.chosen is not None else new_ids[name.key]
        exercises.append(
            WorkoutExerciseInput(
                exercise_id=UUID(exercise_id),
                equipment_id=(
                    UUID(exercise.group.equipment.id) if exercise.group.equipment else None
                ),
                original_name=exercise.source.name,
                loading_convention=exercise.group.loading_convention,
                execution=exercise.group.execution,
                notes=exercise.notes,
                sets=[
                    WorkoutSetInput(
                        set_type=item.set_type,
                        status=SetStatus.COMPLETED,
                        weight_kg=item.weight_kg,
                        repetitions=item.repetitions,
                        rir=item.rir,
                        muscular_failure=item.muscular_failure,
                        notes=item.notes,
                    )
                    for item in exercise.sets
                ],
            )
        )
    return WorkoutInput(
        title=plan.title,
        performed_on=plan.performed_on,
        status=WorkoutStatus.COMPLETED,
        notes=IMPORT_NOTE,
        readiness=readiness_input(plan.source.readiness),
        exercises=exercises,
    )


def cardio_entry(plan: CardioPlan, *, user_id: str) -> CardioEntry:
    note = plan.source.read.note
    content = cardio.CardioInput(
        performed_on=plan.performed_on,
        kind=plan.kind,
        duration_s=plan.duration_s,
        distance_m=plan.distance_m,
        notes=note[:NOTE_MAX_LENGTH] if note else None,
    )
    return CardioEntry(user_id=user_id, original_text=plan.text, **content.model_dump())


def invalid_workout(plan: WorkoutPlan, error: ValidationError) -> str:
    """Why a workout that passed the preview cannot be saved: its date, line and first error."""
    first = error.errors()[0]
    where = ".".join(str(part) for part in first["loc"])
    return (
        f"The workout of {plan.performed_on} (line {plan.source.line}) cannot be saved: "
        f"{where}: {first['msg']}"
    )


def remember_names(session: Session, plan: Plan, *, user_id: str) -> int:
    """Store confirmed names as personal aliases. A name the catalog already gives is skipped."""
    remembered = 0
    for name in plan.names.values():
        if not name.remember or name.chosen is None or not name.key:
            continue
        if name.personal is not None:
            if name.personal.exercise_id == name.chosen.id:
                continue
            name.personal.exercise_id = name.chosen.id
            name.personal.name = name.name
        elif name.matched is not None and name.matched.id == name.chosen.id:
            continue  # The catalog already recognizes this name.
        else:
            session.add(
                UserExerciseAlias(
                    user_id=user_id,
                    exercise_id=name.chosen.id,
                    name=name.name,
                    normalized_name=name.key,
                )
            )
        remembered += 1
    session.flush()
    return remembered


@router.post("/preview")
def preview(
    payload: NotebookInput, session: DatabaseSession, user_id: CurrentUserId
) -> NotebookPreview:
    """Read the text with the given choices. Nothing is stored."""
    return preview_response(build_plan(session, payload, user_id=user_id))


@router.post("/import", status_code=201)
def import_notebook(
    payload: NotebookInput, session: DatabaseSession, user_id: CurrentUserId
) -> NotebookImportResult:
    """Import the included workouts and cardio in one transaction, or nothing."""
    with session.begin():
        plan = build_plan(session, payload, user_id=user_id)
        if not plan.included and not plan.included_cardio:
            raise HTTPException(422, NOTHING_INCLUDED)
        if not plan.can_import:
            raise HTTPException(422, NOT_IMPORTABLE)
        included = plan.included
        used = {exercise.name.key for workout in included for exercise in workout.exercises}
        new_ids = {
            key: catalog.add_pending_exercise(session, plan.names[key].name).id
            for key in sorted(used)
            if plan.names[key].new
        }
        created = []
        for workout in included:
            try:
                payload_input = workout_input(workout, new_ids)
            except ValidationError as error:
                raise HTTPException(422, invalid_workout(workout, error)) from error
            created.append(workouts.create_workout(session, payload_input, user_id=user_id).id)
        session.add_all(cardio_entry(entry, user_id=user_id) for entry in plan.included_cardio)
        remembered = remember_names(session, plan, user_id=user_id)
        result = NotebookImportResult(
            workouts=len(created),
            skipped=len(plan.workouts) - len(created),
            exercises=sum(len(workout.exercises) for workout in included),
            sets=sum(len(item.sets) for workout in included for item in workout.exercises),
            new_exercises=len(new_ids),
            remembered_names=remembered,
            working_sets_without_rir=sum(
                parsed.set_type in WORKING_TYPES and parsed.rir is None
                for workout in included
                for item in workout.exercises
                for parsed in item.sets
            ),
            workout_ids=[UUID(item) for item in created],
            cardio=len(plan.included_cardio),
            cardio_skipped=len(plan.cardio) - len(plan.included_cardio),
        )
    return result
