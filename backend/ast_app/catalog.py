from collections.abc import Collection, Iterable, Sequence
from enum import IntEnum
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from rapidfuzz import fuzz
from sqlalchemy import String, cast, delete, or_, select, update
from sqlalchemy.orm import Session, selectinload

from ast_app.analytics.model import DEFAULT_MUSCLE_MAP_CONFIG
from ast_app.database import get_session
from ast_app.domain import (
    ExerciseStatus,
    MuscleRole,
    RequestStatus,
    normalize_name,
    personal_name_key,
)
from ast_app.identity import CurrentUserId
from ast_app.models import (
    Exercise,
    ExerciseAlias,
    ExerciseMuscle,
    ExerciseRequest,
    Goal,
    PlanProposalItem,
    ProgressionRepRange,
    Recommendation,
    TrainingPlanItem,
    UserExerciseAlias,
    Workout,
    WorkoutExercise,
    utc_now,
)
from ast_app.muscles import (
    apply_assignments,
    assignment_reads,
    keep_unmapped_labels,
    unmapped_reads,
)
from ast_app.planning.own_plan import MUSCLE_REGIONS
from ast_app.planning.plan_text import MUSCLE_KEYS
from ast_app.schemas import (
    AliasRead,
    ExerciseInput,
    ExerciseListRead,
    ExerciseMergeInput,
    ExerciseMetadata,
    ExerciseMusclesUpdate,
    ExerciseRead,
    ExerciseRequestRead,
    NameInput,
)
from ast_app.starter_catalog import added_exercises

router = APIRouter(tags=["Exercise catalog"])
DatabaseSession = Annotated[Session, Depends(get_session)]
EXERCISE_RELATIONS = (
    selectinload(Exercise.aliases),
    selectinload(Exercise.muscle_assignments).joinedload(ExerciseMuscle.muscle),
)


def exercise_response(exercise: Exercise) -> ExerciseRead:
    metadata = ExerciseMetadata.model_validate(exercise)
    return ExerciseRead(
        **metadata.model_dump(),
        id=exercise.id,
        aliases=[
            AliasRead.model_validate(alias)
            for alias in sorted(exercise.aliases, key=lambda item: item.name.casefold())
            if not alias.is_canonical
        ],
        status=exercise.status,
        source=exercise.source,
        muscles=assignment_reads(exercise),
        unmapped_muscle_labels=unmapped_reads(exercise),
    )


def find_exact_exercise(session: Session, name: str) -> Exercise | None:
    return session.scalar(
        select(Exercise)
        .join(ExerciseAlias)
        .where(ExerciseAlias.normalized_name == normalize_name(name))
    )


def resolve_exercise(session: Session, exercise_id: UUID | str) -> Exercise | None:
    exercise = session.get(Exercise, str(exercise_id))
    while exercise is not None and exercise.merged_into_id is not None:
        exercise = session.get(Exercise, exercise.merged_into_id)
    return exercise


def get_catalog_exercise(session: Session, exercise_id: UUID) -> Exercise:
    exercise = session.get(Exercise, str(exercise_id))
    if exercise is None or exercise.status == ExerciseStatus.MERGED:
        raise HTTPException(404, "Exercise not found.")
    return exercise


def make_alias(name: str, *, is_canonical: bool) -> ExerciseAlias:
    return ExerciseAlias(name=name, normalized_name=normalize_name(name), is_canonical=is_canonical)


def create_exercise(
    session: Session,
    payload: ExerciseInput,
    *,
    exercise_id: UUID | str | None = None,
    status: ExerciseStatus = ExerciseStatus.ACTIVE,
    source: str = "User supplied",
) -> Exercise:
    if find_exact_exercise(session, payload.canonical_name) is not None:
        raise HTTPException(409, "An exercise or alias already uses that name.")
    exercise = Exercise(
        **payload.model_dump(mode="json", exclude={"muscles"}),
        id=str(exercise_id) if exercise_id is not None else None,
        status=status,
        source=source,
        aliases=[make_alias(payload.canonical_name, is_canonical=True)],
        unmapped_muscle_labels=[],
    )
    apply_assignments(session, exercise, payload.muscles)
    session.add(exercise)
    session.flush()
    return exercise


def add_pending_exercise(
    session: Session,
    name: str,
    *,
    exercise_id: UUID | str | None = None,
) -> Exercise:
    payload = ExerciseInput(canonical_name=name)
    exercise = create_exercise(
        session, payload, exercise_id=exercise_id, status=ExerciseStatus.PENDING
    )
    session.add(
        ExerciseRequest(
            exercise_id=exercise.id,
            original_name=payload.canonical_name,
            status=RequestStatus.PENDING,
        )
    )
    session.flush()
    return exercise


# The rank of a name that is the same.
EXACT = (3, 100)


def name_rank(names: Collection[str], query: str, *, similar_from: int) -> tuple[int, float]:
    """How well the best of the normalized names fits: exact, prefix, part, or similar letters.

    Letters less similar than ``similar_from`` (rapidfuzz WRatio, 0–100) count as 0.
    """
    if query in names:
        return EXACT
    if any(name.startswith(query) for name in names):
        return (2, 100)
    if any(query in name for name in names):
        return (1, 100)
    return (
        0,
        max((fuzz.WRatio(query, name, score_cutoff=similar_from) for name in names), default=0),
    )


def muscles_of_word(query: str) -> frozenset[str]:
    """The muscles of a word for one as in the text of a plan, so "łydki" finds calf raises."""
    muscle = MUSCLE_KEYS.get(query)
    wanted = MUSCLE_REGIONS[muscle] if muscle is not None else ()
    return frozenset(
        slug
        for region in DEFAULT_MUSCLE_MAP_CONFIG.regions
        if region.slug in wanted
        for slug in region.muscles
    )


class Fit(IntEnum):
    """How an exercise fits a search of the library, the best last."""

    LETTERS = 0
    MUSCLE = 1
    PART = 2
    WORDS = 3
    EXACT = 4


def search_fit(
    exercise: Exercise, words: Sequence[str], muscles: Collection[str]
) -> tuple[Fit, float]:
    """The same name; every word at the start of a word, in any order; every word somewhere; an
    exercise for the searched muscle; else only similar letters. With it how good that is: 100 for a
    name that starts with the search, else how similar the letters are."""
    query = " ".join(words)
    best = (Fit.LETTERS, 0.0)
    if any(
        item.role == MuscleRole.PRIMARY and item.muscle.slug in muscles
        for item in exercise.muscle_assignments
    ):
        best = (Fit.MUSCLE, 0.0)
    for alias in exercise.aliases:
        name = personal_name_key(alias.normalized_name)
        if name == query:
            return (Fit.EXACT, 0.0)
        if name.startswith(query):
            fit = (Fit.WORDS, 100.0)
        elif all(any(part.startswith(word) for part in name.split()) for word in words):
            fit = (Fit.WORDS, fuzz.ratio(query, name))
        elif all(word in name for word in words):
            fit = (Fit.PART, fuzz.ratio(query, name))
        else:
            fit = (Fit.LETTERS, fuzz.WRatio(query, name, score_cutoff=65))
        best = max(best, fit)
    return best


def search_library(
    exercises: Iterable[Exercise], query: str, logged: Collection[str]
) -> list[Exercise]:
    """What a search finds, the best first.

    Of exercises that fit in the same way, the logged ones come first, and those that a later
    version of the catalog added come last: a search and Enter gives what it gave before. Similar
    letters count only when nothing else fits, so a search for "dip" does not end in unrelated
    names.
    """
    words = query.split()
    muscles = muscles_of_word(query)
    added = added_exercises()
    ranked = []
    for exercise in exercises:
        fit, quality = search_fit(exercise, words, muscles)
        if fit == Fit.LETTERS:
            place = (fit, quality, exercise.id in logged, exercise.id not in added)
        else:
            place = (fit, exercise.id in logged, exercise.id not in added, quality)
        ranked.append((fit, quality, place, exercise))
    if any(fit > Fit.LETTERS for fit, *_ in ranked):
        ranked = [item for item in ranked if item[0] > Fit.LETTERS]
    else:
        ranked = [item for item in ranked if item[1] > 0]
    ranked.sort(key=lambda item: item[2], reverse=True)
    return [exercise for *_, exercise in ranked]


def logged_exercises(session: Session, user_id: str) -> set[str]:
    """The exercises of the workouts of this owner."""
    return set(
        session.scalars(
            select(WorkoutExercise.exercise_id)
            .join(Workout, Workout.id == WorkoutExercise.workout_id)
            .where(Workout.user_id == user_id)
            .distinct()
        )
    )


@router.get("/exercises")
def list_exercises(
    session: DatabaseSession,
    user_id: CurrentUserId,
    q: Annotated[str, Query(max_length=120)] = "",
    limit: Annotated[int, Query(ge=1, le=500)] = 500,
) -> list[ExerciseListRead]:
    """The library by name, or what a search finds, best first."""
    query = personal_name_key(q)
    if q.strip() and not query:
        return []
    exercises = session.scalars(
        select(Exercise)
        .where(Exercise.status != ExerciseStatus.MERGED)
        .options(*EXERCISE_RELATIONS)
    ).all()
    logged = logged_exercises(session, user_id)
    ordered = sorted(exercises, key=lambda exercise: exercise.canonical_name.casefold())
    if query:
        ordered = search_library(ordered, query, logged)
    return [
        ExerciseListRead(
            **dict(exercise_response(exercise)),
            logged=exercise.id in logged,
            added_later=exercise.id in added_exercises(),
        )
        for exercise in ordered[:limit]
    ]


@router.post("/exercises", status_code=201)
def post_exercise(payload: ExerciseInput, session: DatabaseSession) -> ExerciseRead:
    exercise = create_exercise(session, payload)
    result = exercise_response(exercise)
    session.commit()
    return result


@router.post("/exercise-requests", status_code=201)
def post_exercise_request(payload: NameInput, session: DatabaseSession) -> ExerciseRead:
    exercise = add_pending_exercise(session, payload.name)
    result = exercise_response(exercise)
    session.commit()
    return result


@router.get("/exercise-requests")
def list_exercise_requests(
    session: DatabaseSession, status: RequestStatus = RequestStatus.PENDING
) -> list[ExerciseRequestRead]:
    requests = session.scalars(
        select(ExerciseRequest)
        .where(ExerciseRequest.status == status)
        .order_by(ExerciseRequest.created_at, ExerciseRequest.id)
    )
    return [ExerciseRequestRead.model_validate(request) for request in requests]


def rename_canonical(session: Session, exercise: Exercise, name: str) -> None:
    normalized = normalize_name(name)
    existing = session.scalar(
        select(ExerciseAlias).where(ExerciseAlias.normalized_name == normalized)
    )
    if existing is not None and existing.exercise_id != exercise.id:
        raise HTTPException(409, "Another exercise or alias already uses that name.")
    canonical = next(alias for alias in exercise.aliases if alias.is_canonical)
    if canonical is existing:
        canonical.name = name
        return
    canonical.is_canonical = False
    session.flush()
    if existing is None:
        exercise.aliases.append(make_alias(name, is_canonical=True))
    else:
        existing.name = name
        existing.is_canonical = True


@router.post("/exercise-requests/{request_id}/approve")
def approve_request(
    request_id: UUID, payload: ExerciseInput, session: DatabaseSession
) -> ExerciseRead:
    request = session.get(ExerciseRequest, str(request_id))
    if request is None:
        raise HTTPException(404, "Exercise request not found.")
    if request.status != RequestStatus.PENDING:
        raise HTTPException(409, "This exercise request has already been resolved.")
    exercise = get_catalog_exercise(session, UUID(request.exercise_id))
    rename_canonical(session, exercise, payload.canonical_name)
    for field, value in payload.model_dump(mode="json", exclude={"muscles"}).items():
        setattr(exercise, field, value)
    apply_assignments(session, exercise, payload.muscles)
    exercise.status = ExerciseStatus.ACTIVE
    request.status = RequestStatus.APPROVED
    request.resolved_exercise_id = exercise.id
    request.resolved_at = utc_now()
    session.flush()
    result = exercise_response(exercise)
    session.commit()
    return result


@router.put("/exercises/{exercise_id}/muscles")
def put_exercise_muscles(
    exercise_id: UUID, payload: ExerciseMusclesUpdate, session: DatabaseSession
) -> ExerciseRead:
    exercise = get_catalog_exercise(session, exercise_id)
    apply_assignments(session, exercise, payload.muscles)
    if payload.unmapped_muscle_labels is not None:
        keep_unmapped_labels(exercise, payload.unmapped_muscle_labels)
    session.flush()
    result = exercise_response(exercise)
    session.commit()
    return result


@router.post("/exercises/{exercise_id}/aliases")
def add_alias(exercise_id: UUID, payload: NameInput, session: DatabaseSession) -> ExerciseRead:
    exercise = get_catalog_exercise(session, exercise_id)
    if find_exact_exercise(session, payload.name) is not None:
        raise HTTPException(409, "An exercise or alias already uses that name.")
    exercise.aliases.append(make_alias(payload.name, is_canonical=False))
    session.flush()
    result = exercise_response(exercise)
    session.commit()
    return result


@router.delete("/exercises/{exercise_id}/aliases/{alias_id}")
def delete_alias(exercise_id: UUID, alias_id: UUID, session: DatabaseSession) -> ExerciseRead:
    exercise = get_catalog_exercise(session, exercise_id)
    alias = session.get(ExerciseAlias, str(alias_id))
    if alias is None or alias.exercise_id != exercise.id or alias.is_canonical:
        raise HTTPException(404, "Alias not found.")
    exercise.aliases.remove(alias)
    session.flush()
    result = exercise_response(exercise)
    session.commit()
    return result


def merged_substitutes(item: PlanProposalItem, source_id: str, target_id: str) -> list[dict]:
    """The offered substitutes after a merge, without the exercise itself or one listed twice."""
    found: dict[str, dict] = {}
    for entry in item.substitutes:
        name = target_id if entry["exercise_id"] == source_id else entry["exercise_id"]
        if name != item.exercise_id:
            found.setdefault(name, entry | {"exercise_id": name})
    return list(found.values())


def with_target(value: Any, source_id: str, target_id: str) -> Any:
    """A stored document with one exercise in place of another."""
    if isinstance(value, dict):
        return {key: with_target(item, source_id, target_id) for key, item in value.items()}
    if isinstance(value, list):
        return [with_target(item, source_id, target_id) for item in value]
    return target_id if value == source_id else value


@router.post("/exercises/{source_id}/merge")
def merge_exercise(
    source_id: UUID, payload: ExerciseMergeInput, session: DatabaseSession
) -> ExerciseRead:
    source = get_catalog_exercise(session, source_id)
    target = get_catalog_exercise(session, payload.target_id)
    if source.id == target.id:
        raise HTTPException(422, "Choose a different exercise as the merge target.")
    if target.status != ExerciseStatus.ACTIVE:
        raise HTTPException(409, "The merge target must be an approved exercise.")

    affected_workouts = select(WorkoutExercise.workout_id).where(
        WorkoutExercise.exercise_id == source.id
    )
    session.execute(
        update(Workout)
        .where(Workout.id.in_(affected_workouts))
        .values(revision=Workout.revision + 1, updated_at=utc_now())
    )
    session.execute(
        update(WorkoutExercise)
        .where(WorkoutExercise.exercise_id == source.id)
        .values(exercise_id=target.id)
    )
    # Saved targets follow the exercise; their snapshots keep the source ID they were made from.
    session.execute(
        update(Recommendation)
        .where(Recommendation.exercise_id == source.id)
        .values(exercise_id=target.id)
    )
    # A repetition range moves unless the owner already set one for the target, which is kept.
    owners_with_target_range = select(ProgressionRepRange.user_id).where(
        ProgressionRepRange.exercise_id == target.id
    )
    session.execute(
        delete(ProgressionRepRange).where(
            ProgressionRepRange.exercise_id == source.id,
            ProgressionRepRange.user_id.in_(owners_with_target_range),
        )
    )
    session.execute(
        update(ProgressionRepRange)
        .where(ProgressionRepRange.exercise_id == source.id)
        .values(exercise_id=target.id, updated_at=utc_now())
    )
    # Goals follow the exercise with their group; their snapshots keep what was shown then.
    session.execute(
        update(Goal)
        .where(Goal.exercise_id == source.id)
        .values(exercise_id=target.id, revision=Goal.revision + 1, updated_at=utc_now())
    )
    # So do the exercises of saved workout proposals and their substitutes.
    session.execute(
        update(PlanProposalItem)
        .where(PlanProposalItem.exercise_id == source.id)
        .values(exercise_id=target.id)
    )
    offering = select(PlanProposalItem).where(
        cast(PlanProposalItem.substitutes, String).contains(source.id)
    )
    for item in session.scalars(offering):
        item.substitutes = merged_substitutes(item, source.id, target.id)
    # A module of an own plan also names what the plan has there and similar exercises.
    naming = select(PlanProposalItem).where(
        or_(
            cast(PlanProposalItem.details, String).contains(source.id),
            cast(PlanProposalItem.reasons, String).contains(source.id),
        )
    )
    for item in session.scalars(naming):
        item.details = with_target(item.details, source.id, target.id)
        item.reasons = with_target(item.reasons, source.id, target.id)
    # So do the lines of own plans. Two lines of one exercise then count as the first of them.
    session.execute(
        update(TrainingPlanItem)
        .where(TrainingPlanItem.exercise_id == source.id)
        .values(exercise_id=target.id)
    )
    # Personal aliases follow the exercise; each stays with its owner and keeps its name.
    session.execute(
        update(UserExerciseAlias)
        .where(UserExerciseAlias.exercise_id == source.id)
        .values(exercise_id=target.id, updated_at=utc_now())
    )
    for alias in list(source.aliases):
        alias.is_canonical = False
        alias.exercise = target
    source.status = ExerciseStatus.MERGED
    source.merged_into_id = target.id
    request = session.scalar(
        select(ExerciseRequest).where(
            ExerciseRequest.exercise_id == source.id,
            ExerciseRequest.status == RequestStatus.PENDING,
        )
    )
    if request is not None:
        request.status = RequestStatus.MERGED
        request.resolved_exercise_id = target.id
        request.resolved_at = utc_now()
    session.flush()
    result = exercise_response(target)
    session.commit()
    return result
