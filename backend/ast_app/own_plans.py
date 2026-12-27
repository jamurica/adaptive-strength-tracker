"""The own training plans of an owner: saving them, their revisions and which one is on.

The rules live in the pure ``ast_app.planning.own_plan``. Every change of a plan is a new revision,
and a saved one is never changed (DECISIONS 093).
"""

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Self
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ConfigDict, Field, StringConstraints, field_validator, model_validator
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload

from ast_app import catalog
from ast_app.database import get_session
from ast_app.domain import LoadingConvention, PlanMuscle, WorkoutStatus
from ast_app.identity import CurrentUserId
from ast_app.models import (
    Exercise,
    TrainingPlan,
    TrainingPlanItem,
    TrainingPlanModule,
    TrainingPlanRevision,
    Workout,
    WorkoutExercise,
    utc_now,
)
from ast_app.observation_store import load_muscle_assignments
from ast_app.planning.own_plan import (
    MAX_ITEMS,
    MAX_LOAD_KG,
    MAX_MODULES,
    MAX_PLACES,
    MAX_REPS,
    MAX_SETS,
    PlanLine,
    PlanModule,
    one_round,
)
from ast_app.planning.own_workout import own_plan_rules
from ast_app.planning.plan_hints import muscle_subject, swap_subject
from ast_app.planning.regions import RegionMap
from ast_app.schemas import APIModel, CalendarDate, NameInput

router = APIRouter(prefix="/plans", tags=["Own training plans"])
DatabaseSession = Annotated[Session, Depends(get_session)]

Label = Annotated[str, StringConstraints(pattern=r"^[A-Z][0-9]?$")]
ModuleName = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]
PlanLoad = Annotated[float, Field(ge=0, le=MAX_LOAD_KG, allow_inf_nan=False)]
PlanRep = Annotated[int, Field(ge=1, le=MAX_REPS)]

CHANGED = "The plan was changed in the meantime. Reload it and try again."


class PlanItemInput(APIModel):
    """An exercise or a muscle. What is null is left to AST."""

    exercise_id: UUID | None = None
    muscle: PlanMuscle | None = None
    sets: int | None = Field(default=None, ge=1, le=MAX_SETS)
    rep_min: PlanRep | None = None
    rep_max: PlanRep | None = None
    target_load_kg: PlanLoad | None = None
    # When the owner wants to have reached the target. Only for the comparison with the recent pace.
    target_by: CalendarDate | None = None
    start_load_kg: PlanLoad | None = None
    # How the loads are logged. Without one, as the owner logs the exercise.
    loading_convention: LoadingConvention | None = None

    @property
    def has_load(self) -> bool:
        return self.target_load_kg is not None or self.start_load_kg is not None

    @model_validator(mode="after")
    def one_thing_with_its_values(self) -> Self:
        if (self.exercise_id is None) == (self.muscle is None):
            raise ValueError("A line needs an exercise or a muscle, and not both.")
        if (self.rep_min is None) != (self.rep_max is None):
            raise ValueError("A repetition range needs both ends.")
        if self.rep_min is not None and self.rep_max is not None and self.rep_min >= self.rep_max:
            raise ValueError("The first repetition number must be lower than the second.")
        if self.muscle is not None and self.has_load:
            raise ValueError("A load needs an exercise. A muscle alone has none.")
        if self.target_by is not None and self.target_load_kg is None:
            raise ValueError("A date needs a target load.")
        if not self.has_load:
            self.loading_convention = None
        return self


class PlanModuleInput(APIModel):
    label: Label
    name: ModuleName | None = None
    items: list[PlanItemInput] = Field(min_length=1, max_length=MAX_ITEMS)

    @field_validator("name")
    @classmethod
    def no_empty_name(cls, value: str | None) -> str | None:
        return value or None


class PlanContent(APIModel):
    """What a revision holds."""

    modules: list[PlanModuleInput] = Field(min_length=1, max_length=MAX_MODULES)
    order: list[Label] = Field(min_length=1, max_length=MAX_PLACES)

    @model_validator(mode="after")
    def known_modules(self) -> Self:
        labels = [module.label for module in self.modules]
        if len(set(labels)) != len(labels):
            raise ValueError("Two modules have the same letter.")
        if missing := [label for label in self.order if label not in labels]:
            raise ValueError(f"The order names {missing[0]}, which is no module of the plan.")
        return self


class HintKey(APIModel):
    """What a hint is about: a muscle, or an exercise that a module names (``own_plan_hints``)."""

    model_config = ConfigDict(frozen=True)

    muscle: PlanMuscle | None = None
    module: Label | None = None
    exercise_id: UUID | None = None

    @model_validator(mode="after")
    def one_subject(self) -> Self:
        swap = self.module is not None and self.exercise_id is not None
        muscle_alone = self.module is None and self.exercise_id is None
        if not (swap if self.muscle is None else muscle_alone):
            raise ValueError("A hint is about a muscle, or about an exercise of a module.")
        return self


# Every muscle, and every line of a plan.
MAX_HIDDEN = 200


class HiddenHint(APIModel):
    """A hint that was hidden in the form, before the plan is saved."""

    key: HintKey
    # The ``subject`` of the hint at that moment. With another one the hint is there again.
    subject: Annotated[str, StringConstraints(max_length=40)]


class PlanInput(NameInput, PlanContent):
    # Where the next workout is in ``order``. Null goes on where the plan is.
    next_place: int | None = Field(default=None, ge=0, lt=MAX_PLACES)
    hidden_hints: list[HiddenHint] = Field(default_factory=list, max_length=MAX_HIDDEN)

    @model_validator(mode="after")
    def place_in_the_order(self) -> Self:
        if self.next_place is not None and self.next_place >= len(self.order):
            raise ValueError("The next workout is not in the order.")
        return self


class PlanCreate(PlanInput):
    activate: bool = False


class PlanUpdate(PlanInput):
    # False: the hints that were hidden for the saved plan are shown again.
    keep_hidden: bool = True
    # The revision that the change was made from.
    revision: int = Field(ge=1)


class PlanItemRead(APIModel):
    exercise_id: UUID | None
    exercise_name: str | None
    muscle: PlanMuscle | None
    sets: int | None
    rep_min: int | None
    rep_max: int | None
    target_load_kg: float | None
    target_by: date | None
    start_load_kg: float | None
    loading_convention: LoadingConvention | None


class PlanModuleRead(APIModel):
    label: str
    name: str | None
    items: list[PlanItemRead]


class PlanRead(APIModel):
    id: UUID
    name: str
    active: bool
    activated_at: datetime | None
    created_at: datetime
    revision: int
    revised_at: datetime
    order: list[str]
    modules: list[PlanModuleRead]


REVISIONS = (
    selectinload(TrainingPlan.revisions)
    .selectinload(TrainingPlanRevision.modules)
    .selectinload(TrainingPlanModule.items)
)


def owned_plans(session: Session, *, user_id: str) -> Sequence[TrainingPlan]:
    return session.scalars(
        select(TrainingPlan)
        .where(TrainingPlan.user_id == user_id)
        .options(REVISIONS, selectinload(TrainingPlan.marks))
        .order_by(TrainingPlan.created_at, TrainingPlan.id)
    ).all()


def get_plan(session: Session, plan_id: UUID, *, user_id: str) -> TrainingPlan:
    row = session.scalar(
        select(TrainingPlan)
        .where(TrainingPlan.id == str(plan_id), TrainingPlan.user_id == user_id)
        .options(REVISIONS, selectinload(TrainingPlan.marks))
    )
    if row is None:
        raise HTTPException(404, "Plan not found.")
    return row


def active_plan(session: Session, *, user_id: str) -> TrainingPlan | None:
    return session.scalar(
        select(TrainingPlan)
        .where(TrainingPlan.user_id == user_id, TrainingPlan.activated_at.is_not(None))
        .options(REVISIONS, selectinload(TrainingPlan.marks))
    )


# Reading.


def module_items(module: TrainingPlanModule) -> list[TrainingPlanItem]:
    """The lines without a second one of the same exercise, which a merge of two can leave."""
    seen: set[str] = set()
    found = []
    for item in module.items:
        if item.exercise_id is not None:
            if item.exercise_id in seen:
                continue
            seen.add(item.exercise_id)
        found.append(item)
    return found


def plan_modules(revision: TrainingPlanRevision) -> tuple[PlanModule, ...]:
    """The modules of a revision for the pure rules."""

    def load(value: float | None) -> Decimal | None:
        return None if value is None else Decimal(str(value))

    return tuple(
        PlanModule(
            label=module.label,
            name=module.name,
            lines=tuple(
                PlanLine(
                    exercise_id=item.exercise_id,
                    muscle=PlanMuscle(item.muscle) if item.muscle else None,
                    sets=item.sets,
                    rep_range=(item.rep_min, item.rep_max)
                    if item.rep_min is not None and item.rep_max is not None
                    else None,
                    target_load_kg=load(item.target_load_kg),
                    target_by=item.target_by,
                    start_load_kg=load(item.start_load_kg),
                    loading_convention=LoadingConvention(item.loading_convention)
                    if item.loading_convention
                    else None,
                )
                for item in module_items(module)
            ),
        )
        for module in revision.modules
    )


def exercise_names(session: Session, plans: Iterable[TrainingPlan]) -> dict[str, str]:
    used = {
        item.exercise_id
        for plan in plans
        for module in plan.current.modules
        for item in module.items
        if item.exercise_id is not None
    }
    rows = session.execute(
        select(Exercise.id, Exercise.canonical_name).where(Exercise.id.in_(used))
    ).tuples()
    return dict(rows.all())


def plan_read(plan: TrainingPlan, names: dict[str, str]) -> PlanRead:
    revision = plan.current
    return PlanRead(
        id=plan.id,
        name=plan.name,
        active=plan.activated_at is not None,
        activated_at=plan.activated_at,
        created_at=plan.created_at,
        revision=revision.number,
        revised_at=revision.created_at,
        order=revision.places,
        modules=[
            PlanModuleRead(
                label=module.label,
                name=module.name,
                items=[
                    PlanItemRead(
                        exercise_id=item.exercise_id,
                        exercise_name=names.get(item.exercise_id or ""),
                        muscle=item.muscle,
                        sets=item.sets,
                        rep_min=item.rep_min,
                        rep_max=item.rep_max,
                        target_load_kg=item.target_load_kg,
                        target_by=item.target_by,
                        start_load_kg=item.start_load_kg,
                        loading_convention=item.loading_convention,
                    )
                    for item in module_items(module)
                ],
            )
            for module in revision.modules
        ],
    )


def one_read(session: Session, plan: TrainingPlan) -> PlanRead:
    return plan_read(plan, exercise_names(session, [plan]))


# Saving.


@dataclass(frozen=True, slots=True)
class Line:
    """A line as it is stored, to compare a change with what is there."""

    exercise_id: str | None
    muscle: str | None
    sets: int | None
    rep_min: int | None
    rep_max: int | None
    target_load_kg: float | None
    target_by: date | None
    start_load_kg: float | None
    loading_convention: str | None


LINE_FIELDS = tuple(Line.__dataclass_fields__)

# Where 0 kg is a load: nothing added, or no assistance left.
ZERO_LOADS = frozenset({LoadingConvention.ADDED, LoadingConvention.ASSISTANCE})


def zero_without_meaning(
    convention: LoadingConvention | None, *loads: float | Decimal | None
) -> bool:
    """0 kg as a target or as the first load, where it says nothing."""
    return convention is not None and convention not in ZERO_LOADS and 0 in loads


def usual_convention(session: Session, exercise: Exercise, *, user_id: str) -> LoadingConvention:
    """How the owner logged the exercise last, or what the library says."""
    last = session.scalar(
        select(WorkoutExercise.loading_convention)
        .join(Workout, WorkoutExercise.workout_id == Workout.id)
        .where(Workout.user_id == user_id, WorkoutExercise.exercise_id == exercise.id)
        .order_by(Workout.performed_on.desc(), Workout.created_at.desc(), WorkoutExercise.position)
        .limit(1)
    )
    return LoadingConvention(last or exercise.loading_convention)


def stored_line(session: Session, item: PlanItemInput, *, user_id: str) -> Line:
    exercise = None
    if item.exercise_id is not None:
        exercise = catalog.resolve_exercise(session, item.exercise_id)
        if exercise is None:
            raise HTTPException(404, "Exercise not found.")
    convention = item.loading_convention
    if exercise is not None and item.has_load:
        convention = convention or usual_convention(session, exercise, user_id=user_id)
        if convention == LoadingConvention.BODYWEIGHT:
            raise HTTPException(
                422, f"{exercise.canonical_name} is logged without a load, so it takes none here."
            )
        if zero_without_meaning(convention, item.target_load_kg, item.start_load_kg):
            raise HTTPException(
                422,
                f"{exercise.canonical_name} needs more than 0 kg. Only added weight and assistance "
                "can be 0.",
            )
    return Line(
        exercise_id=exercise.id if exercise else None,
        muscle=item.muscle,
        sets=item.sets,
        rep_min=item.rep_min,
        rep_max=item.rep_max,
        target_load_kg=item.target_load_kg,
        target_by=item.target_by,
        start_load_kg=item.start_load_kg,
        loading_convention=convention,
    )


type Content = tuple[tuple[str, ...], list[tuple[str, str | None, list[Line]]]]


def stored_content(session: Session, payload: PlanContent, *, user_id: str) -> Content:
    modules = []
    for module in payload.modules:
        lines = [stored_line(session, item, user_id=user_id) for item in module.items]
        named = [line.exercise_id for line in lines if line.exercise_id is not None]
        if len(set(named)) != len(named):
            raise HTTPException(422, f"Module {module.label} has the same exercise twice.")
        modules.append((module.label, module.name, lines))
    return one_round(payload.order), modules


def lines_of(items: Iterable[TrainingPlanItem]) -> list[Line]:
    return [Line(**{name: getattr(item, name) for name in LINE_FIELDS}) for item in items]


def content_of(revision: TrainingPlanRevision) -> Content:
    return tuple(revision.places), [
        (module.label, module.name, lines_of(module.items)) for module in revision.modules
    ]


def same_workouts(plan: TrainingPlan, revision: TrainingPlanRevision) -> bool:
    """Whether the plan still asks for the workouts of this revision (DECISIONS 103).

    A target load and its date only say where the owner wants to be, so they change no workout.
    """

    def asked(item: TrainingPlanRevision) -> Content:
        places, modules = content_of(item)
        return places, [
            (
                label,
                name,
                [
                    replace(
                        line,
                        target_load_kg=None,
                        target_by=None,
                        # Without a load of its own the line does not say how one is logged.
                        loading_convention=line.loading_convention
                        if line.start_load_kg is not None
                        else None,
                    )
                    for line in lines
                ],
            )
            for label, name, lines in modules
        ]

    later = [item for item in plan.revisions if item.number > revision.number]
    return all(item.first_place is None and asked(item) == asked(revision) for item in later)


def content_with_exercise(
    revision: TrainingPlanRevision, label: str, index: int, exercise_id: str
) -> Content:
    """The revision with another exercise on one line. The sets and the range stay.

    The loads go, because they belong to the exercise that was there.
    """
    modules = []
    for module in revision.modules:
        lines = lines_of(module_items(module))
        if module.label == label:
            if any(line.exercise_id == exercise_id for n, line in enumerate(lines) if n != index):
                raise HTTPException(409, f"Module {label} already has this exercise.")
            lines[index] = replace(
                lines[index],
                exercise_id=exercise_id,
                muscle=None,
                target_load_kg=None,
                target_by=None,
                start_load_kg=None,
                loading_convention=None,
            )
        modules.append((module.label, module.name, lines))
    return tuple(revision.places), modules


def known_workouts(session: Session, *, user_id: str) -> tuple[date | None, list[str]]:
    """The last day with a completed workout and the workouts of that day.

    They and everything earlier belong to the time before the revision that is being saved.
    """
    done = (Workout.user_id == user_id, Workout.status == WorkoutStatus.COMPLETED)
    last = session.scalar(select(func.max(Workout.performed_on)).where(*done))
    if last is None:
        return None, []
    day = select(Workout.id).where(*done, Workout.performed_on == last).order_by(Workout.id)
    return last, list(session.scalars(day))


def new_revision(
    session: Session, content: Content, *, number: int, first_place: int | None, user_id: str
) -> TrainingPlanRevision:
    """The plan from now on. It is stored only once a plan has it."""
    places, modules = content
    known_on, known = known_workouts(session, user_id=user_id)
    return TrainingPlanRevision(
        number=number,
        places=list(places),
        first_place=None if first_place is None else first_place % len(places),
        known_on=known_on,
        known_workouts=known,
        modules=[
            TrainingPlanModule(
                position=position,
                label=label,
                name=name,
                items=[
                    TrainingPlanItem(
                        position=index, **{name: getattr(line, name) for name in LINE_FIELDS}
                    )
                    for index, line in enumerate(lines)
                ],
            )
            for position, (label, name, lines) in enumerate(modules)
        ],
    )


def add_revision(
    session: Session, plan: TrainingPlan, content: Content, first_place: int | None
) -> TrainingPlanRevision:
    before = plan.current if plan.revisions else None
    number = before.number + 1 if before is not None else 1
    revision = new_revision(
        session, content, number=number, first_place=first_place, user_id=plan.user_id
    )
    revision.hidden_hints = stored_hints(hidden_in(session, revision, before=before))
    plan.revisions.append(revision)
    return revision


# Hidden hints.


def stored_hints(hidden: Iterable[HintKey]) -> list[dict[str, str]] | None:
    found = [key.model_dump(mode="json", exclude_none=True) for key in dict.fromkeys(hidden)]
    return found or None


def current_keys(session: Session, revision: TrainingPlanRevision) -> list[HintKey]:
    """The hidden hints. An exercise that was merged since then is now another one."""
    found = []
    for item in revision.hidden_hints or ():
        key = HintKey.model_validate(item)
        if key.exercise_id is not None:
            exercise = catalog.resolve_exercise(session, key.exercise_id)
            if exercise is None:
                continue
            key = key.model_copy(update={"exercise_id": UUID(exercise.id)})
        found.append(key)
    return found


type Subjects = Callable[[TrainingPlanRevision, HintKey], str | None]


def hint_subjects(session: Session) -> Subjects:
    """What of a plan each hint is about, by the muscles that the library has now.

    Two revisions are always compared by the same muscles, so an edit of an exercise is no change of
    the plan.
    """
    muscles = load_muscle_assignments(session)
    regions = RegionMap(own_plan_rules())

    def credits(exercise_id: str) -> dict[str, float]:
        return dict(regions.credits(muscles.get(exercise_id, ())))

    def subject(revision: TrainingPlanRevision, key: HintKey) -> str | None:
        modules = plan_modules(revision)
        if key.muscle is not None:
            return muscle_subject(revision.places, modules, key.muscle, credits)
        assert key.module is not None and key.exercise_id is not None
        return swap_subject(modules, key.module, str(key.exercise_id))

    return subject


def hidden_in(
    session: Session,
    revision: TrainingPlanRevision,
    *,
    before: TrainingPlanRevision | None = None,
    here: Iterable[HiddenHint] = (),
) -> list[HintKey]:
    """The hints that stay hidden in a plan: those of the plan ``before`` it and those of the form.

    Each only while the plan has the same for what the hint is about. Other changes do not bring it
    back (user decision, DECISIONS 100).
    """
    earlier = current_keys(session, before) if before is not None else []
    if not earlier and not (here := list(here)):
        return []
    subject = hint_subjects(session)
    found = [
        key
        for key in earlier
        if before is not None and subject(revision, key) == subject(before, key) is not None
    ]
    found += [item.key for item in here if item.subject == subject(revision, item.key)]
    return list(dict.fromkeys(found))


def switch_off(session: Session, *, user_id: str) -> None:
    session.execute(
        update(TrainingPlan)
        .where(TrainingPlan.user_id == user_id, TrainingPlan.activated_at.is_not(None))
        .values(activated_at=None)
    )


@router.get("")
def list_plans(session: DatabaseSession, user_id: CurrentUserId) -> list[PlanRead]:
    plans = owned_plans(session, user_id=user_id)
    names = exercise_names(session, plans)
    return [plan_read(plan, names) for plan in plans]


@router.post("", status_code=201)
def create_plan(payload: PlanCreate, session: DatabaseSession, user_id: CurrentUserId) -> PlanRead:
    with session.begin():
        content = stored_content(session, payload, user_id=user_id)
        if payload.activate:
            switch_off(session, user_id=user_id)
        plan = TrainingPlan(
            user_id=user_id,
            name=payload.name,
            activated_at=utc_now() if payload.activate else None,
        )
        session.add(plan)
        revision = add_revision(session, plan, content, payload.next_place)
        hidden = hidden_in(session, revision, here=payload.hidden_hints)
        revision.hidden_hints = stored_hints(hidden)
        session.flush()
        return one_read(session, plan)


@router.get("/{plan_id}")
def read_plan(plan_id: UUID, session: DatabaseSession, user_id: CurrentUserId) -> PlanRead:
    return one_read(session, get_plan(session, plan_id, user_id=user_id))


@router.put("/{plan_id}")
def change_plan(
    plan_id: UUID, payload: PlanUpdate, session: DatabaseSession, user_id: CurrentUserId
) -> PlanRead:
    """Save a change as the next revision. A new name alone needs none."""
    with session.begin():
        plan = get_plan(session, plan_id, user_id=user_id)
        if payload.revision != plan.current.number:
            raise HTTPException(409, CHANGED)
        content = stored_content(session, payload, user_id=user_id)
        plan.name = payload.name
        before = plan.current
        if content != content_of(before) or payload.next_place is not None:
            add_revision(session, plan, content, payload.next_place)
        hidden = hidden_in(
            session,
            plan.current,
            before=before if payload.keep_hidden else None,
            here=payload.hidden_hints,
        )
        plan.current.hidden_hints = stored_hints(hidden)
        session.flush()
        return one_read(session, plan)


@router.delete("/{plan_id}", status_code=204)
def delete_plan(plan_id: UUID, session: DatabaseSession, user_id: CurrentUserId) -> None:
    """Remove a plan with its revisions. Workouts and saved proposals stay."""
    with session.begin():
        session.delete(get_plan(session, plan_id, user_id=user_id))


@router.post("/{plan_id}/activate")
def activate_plan(plan_id: UUID, session: DatabaseSession, user_id: CurrentUserId) -> PlanRead:
    """Switch a plan on, and with that any other one off."""
    with session.begin():
        plan = get_plan(session, plan_id, user_id=user_id)
        if plan.activated_at is None:
            switch_off(session, user_id=user_id)
            plan.activated_at = utc_now()
            session.flush()
        return one_read(session, plan)


@router.post("/{plan_id}/deactivate")
def deactivate_plan(plan_id: UUID, session: DatabaseSession, user_id: CurrentUserId) -> PlanRead:
    with session.begin():
        plan = get_plan(session, plan_id, user_id=user_id)
        plan.activated_at = None
        session.flush()
        return one_read(session, plan)
