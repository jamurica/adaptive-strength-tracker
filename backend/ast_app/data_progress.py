"""How much of the data for the next stages is recorded (docs/ROADMAP.md, "What waits for data").

Counts only: what is recorded, what the roadmap asks for and what is missing. Everything is computed
from the owner's completed workouts and saved proposals on request, and nothing is stored.
"""

from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from datetime import date, timedelta
from enum import StrEnum
from statistics import median
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ast_app.analytics import SetObservation
from ast_app.analytics.progression import WORKING_TYPES
from ast_app.database import get_session
from ast_app.domain import ProfileName, ProposalStatus, SetStatus, WorkoutStatus
from ast_app.identity import CurrentUserId
from ast_app.models import PlanProposal, ReadinessLog, Workout
from ast_app.next_workout import Planner, stored_profile
from ast_app.observation_store import LighterDays
from ast_app.schemas import APIModel
from ast_app.user_settings import OwnerChoices

router = APIRouter(tags=["Data progress"])
DatabaseSession = Annotated[Session, Depends(get_session)]

# A workout with RIR: at least this share, in percent, of its completed working sets has one.
RIR_SHARE = 80


class DataCount(StrEnum):
    """A count that the roadmap sets a condition for, in the order of the page."""

    RIR_WORKOUTS = "rir_workouts"
    RIR_WEEKS = "rir_weeks"
    READINESS_WORKOUTS = "readiness_workouts"
    READINESS_WITH_RIR = "readiness_with_rir"
    ENERGY_BELOW_MEDIAN = "energy_below_median"
    ENERGY_ABOVE_MEDIAN = "energy_above_median"
    PROPOSALS_WITH_OUTCOME = "proposals_with_outcome"
    LIGHTER_WEEKS_OR_BREAKS = "lighter_weeks_or_breaks"


NEEDED = {
    DataCount.RIR_WORKOUTS: 24,
    DataCount.RIR_WEEKS: 8,
    DataCount.READINESS_WORKOUTS: 30,
    DataCount.READINESS_WITH_RIR: 20,
    DataCount.ENERGY_BELOW_MEDIAN: 10,
    DataCount.ENERGY_ABOVE_MEDIAN: 10,
    DataCount.PROPOSALS_WITH_OUTCOME: 20,
    DataCount.LIGHTER_WEEKS_OR_BREAKS: 2,
}
# Days in a row without training that make a break.
BREAK_DAYS = 7


class CountRead(APIModel):
    key: DataCount
    recorded: int
    needed: int
    missing: int


class DataProgressRead(APIModel):
    counts: list[CountRead]
    # The profile of the counted proposals: the condition asks for one profile.
    proposal_profile: ProfileName


def completed_working_sets(observations: Iterable[SetObservation]) -> Iterator[SetObservation]:
    """The sets that can have an RIR here: no warm-ups, back-off or drop sets."""
    for item in observations:
        if item.set_type in WORKING_TYPES and item.status == SetStatus.COMPLETED:
            yield item


def workouts_with_rir(observations: Iterable[SetObservation]) -> dict[str, date]:
    """Workouts, with their dates, in which enough completed working sets have an RIR."""
    sets: dict[str, list[bool]] = defaultdict(list)
    dates: dict[str, date] = {}
    for item in completed_working_sets(observations):
        sets[item.workout_id].append(item.rir is not None)
        dates[item.workout_id] = item.performed_on
    return {
        workout_id: dates[workout_id]
        for workout_id, recorded in sets.items()
        if 100 * sum(recorded) >= RIR_SHARE * len(recorded)
    }


def lighter_weeks_and_breaks(
    training_days: Iterable[date], weeks: Iterable[LighterDays], today: date
) -> int:
    """Lighter weeks that are over and had a workout, and breaks that a workout ended.

    A week without a workout is a break when it is long enough, and only then.
    """
    days = sorted(set(training_days))
    trained = sum(week.ends_on < today and any(map(week.has, days)) for week in weeks)
    long = timedelta(days=BREAK_DAYS)
    return trained + sum(b - a > long for a, b in zip(days, days[1:], strict=False))


def count_data(
    with_rir: Mapping[str, date],
    energy: Mapping[str, int],
    proposals_with_outcome: int,
    lighter_or_breaks: int,
) -> dict[DataCount, int]:
    """``energy`` holds the workouts that have sleep, energy and soreness."""
    middle = median(energy.values()) if energy else 0
    return {
        DataCount.RIR_WORKOUTS: len(with_rir),
        DataCount.RIR_WEEKS: len({day.isocalendar()[:2] for day in with_rir.values()}),
        DataCount.READINESS_WORKOUTS: len(energy),
        DataCount.READINESS_WITH_RIR: len(energy.keys() & with_rir.keys()),
        DataCount.ENERGY_BELOW_MEDIAN: sum(value < middle for value in energy.values()),
        DataCount.ENERGY_ABOVE_MEDIAN: sum(value > middle for value in energy.values()),
        DataCount.PROPOSALS_WITH_OUTCOME: proposals_with_outcome,
        DataCount.LIGHTER_WEEKS_OR_BREAKS: lighter_or_breaks,
    }


def energy_of_complete_entries(session: Session, *, user_id: str) -> dict[str, int]:
    rows = session.execute(
        select(ReadinessLog.workout_id, ReadinessLog.energy)
        .join(Workout, ReadinessLog.workout_id == Workout.id)
        .where(
            Workout.user_id == user_id,
            Workout.status == WorkoutStatus.COMPLETED,
            ReadinessLog.sleep_hours.is_not(None),
            ReadinessLog.energy.is_not(None),
            ReadinessLog.soreness.is_not(None),
        )
    )
    return {workout_id: energy for workout_id, energy in rows if energy is not None}


def accepted_proposals(session: Session, *, user_id: str) -> Sequence[PlanProposal]:
    """Those that AST chose. In a module of an own plan the owner did, so it says nothing here."""
    accepted = (ProposalStatus.ACCEPTED, ProposalStatus.MODIFIED)
    return session.scalars(
        select(PlanProposal)
        .where(
            PlanProposal.user_id == user_id,
            PlanProposal.status.in_(accepted),
            PlanProposal.plan_module.is_(None),
        )
        .options(selectinload(PlanProposal.items))
    ).all()


@router.get("/data-progress")
def get_data_progress(
    session: DatabaseSession, choices: OwnerChoices, user_id: CurrentUserId
) -> DataProgressRead:
    """What is recorded for the stages that wait for data, beside what they ask for."""
    planner = Planner(session, choices, user_id)
    by_profile = Counter(
        stored_profile(row)
        for row in accepted_proposals(session, user_id=user_id)
        if planner.outcome(row) is not None
    )
    # The profile with the most of them; the one in use when several have as many.
    profile = max(ProfileName, key=lambda name: (by_profile[name], name == choices.profile))
    counts = count_data(
        workouts_with_rir(planner.observations),
        energy_of_complete_entries(session, user_id=user_id),
        by_profile[profile],
        lighter_weeks_and_breaks(
            (item.performed_on for item in planner.observations),
            planner.lighter_weeks,
            date.today(),
        ),
    )
    return DataProgressRead(
        counts=[
            CountRead(
                key=key, recorded=counts[key], needed=needed, missing=max(0, needed - counts[key])
            )
            for key, needed in NEEDED.items()
        ],
        proposal_profile=profile,
    )
