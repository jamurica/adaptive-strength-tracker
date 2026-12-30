"""Cardio: swimming, running, cycling and the like, each with a time, a distance or both.

An entry is no workout. No other module but the dashboard, the notebook import and the file with
all data reads it, so it changes no load, proposal, plan, record or data condition (DECISIONS 118).
"""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Annotated, Literal, NamedTuple, Self
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import AwareDatetime, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from ast_app.cardio_pace import PaceUnit, metres_per_second, pace_of
from ast_app.database import get_session
from ast_app.domain import MAX_CARDIO_METRES, MAX_CARDIO_SECONDS, CardioKind
from ast_app.identity import CurrentUserId
from ast_app.models import CardioEntry, utc_now
from ast_app.schemas import APIModel, CalendarDate, Note

router = APIRouter(prefix="/cardio", tags=["Cardio"])
DatabaseSession = Annotated[Session, Depends(get_session)]

DurationS = Annotated[int, Field(strict=True, ge=1, le=MAX_CARDIO_SECONDS)]
DistanceM = Annotated[int, Field(strict=True, ge=1, le=MAX_CARDIO_METRES)]
WEEKS = 12


class CardioInput(APIModel):
    performed_on: CalendarDate
    kind: CardioKind
    duration_s: DurationS | None = None
    distance_m: DistanceM | None = None
    notes: Note | None = None

    @model_validator(mode="after")
    def records_a_value(self) -> Self:
        if self.duration_s is None and self.distance_m is None:
            raise ValueError("Give a time or a distance.")
        return self


class PaceRead(APIModel):
    value: float
    unit: PaceUnit


class CardioRead(CardioInput):
    id: UUID
    # The line of the notebook that it was imported from.
    original_text: str | None
    # None without both the time and the distance.
    pace: PaceRead | None
    created_at: AwareDatetime
    updated_at: AwareDatetime


class CardioTotals(APIModel):
    entries: int
    duration_s: int
    distance_m: int
    # Entries that the sums cannot count.
    without_duration: int
    without_distance: int


class CardioWeek(CardioTotals):
    week_start: CalendarDate


class CardioBest(APIModel):
    kind: CardioKind
    entries: int
    longest: CardioRead
    # The time decides only while no entry of the kind has a distance.
    longest_by: Literal["distance", "duration"]
    # None without an entry that has both values.
    fastest: CardioRead | None


class CardioSummary(APIModel):
    weeks: list[CardioWeek]
    bests: list[CardioBest]


def pace_read(kind: CardioKind, duration_s: int | None, distance_m: int | None) -> PaceRead | None:
    pace = pace_of(kind, duration_s, distance_m)
    return PaceRead(value=pace.value, unit=pace.unit) if pace else None


def entry_read(entry: CardioEntry) -> CardioRead:
    return CardioRead(
        id=UUID(entry.id),
        performed_on=entry.performed_on,
        kind=CardioKind(entry.kind),
        duration_s=entry.duration_s,
        distance_m=entry.distance_m,
        notes=entry.notes,
        original_text=entry.original_text,
        pace=pace_read(CardioKind(entry.kind), entry.duration_s, entry.distance_m),
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )


def owner_entries(session: Session, *, user_id: str) -> list[CardioEntry]:
    """Newest first."""
    return list(
        session.scalars(
            select(CardioEntry)
            .where(CardioEntry.user_id == user_id)
            .order_by(
                CardioEntry.performed_on.desc(), CardioEntry.created_at.desc(), CardioEntry.id
            )
        )
    )


def get_entry(session: Session, entry_id: UUID, *, user_id: str) -> CardioEntry:
    entry = session.scalar(
        select(CardioEntry).where(CardioEntry.id == str(entry_id), CardioEntry.user_id == user_id)
    )
    if entry is None:
        raise HTTPException(404, "Cardio entry not found.")
    return entry


def monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def totals(entries: Sequence[CardioEntry]) -> CardioTotals:
    return CardioTotals(
        entries=len(entries),
        duration_s=sum(entry.duration_s or 0 for entry in entries),
        distance_m=sum(entry.distance_m or 0 for entry in entries),
        without_duration=sum(entry.duration_s is None for entry in entries),
        without_distance=sum(entry.distance_m is None for entry in entries),
    )


def weekly(entries: Iterable[CardioEntry], *, today: date, weeks: int) -> list[CardioWeek]:
    """The last calendar weeks up to ``today``, oldest first, also those without an entry."""
    by_week: dict[date, list[CardioEntry]] = defaultdict(list)
    for entry in entries:
        if entry.performed_on <= today:
            by_week[monday(entry.performed_on)].append(entry)
    current = monday(today)
    result = []
    for back in range(weeks - 1, -1, -1):
        start = current - timedelta(weeks=back)
        found = totals(by_week.get(start, []))
        result.append(CardioWeek(week_start=start, **found.model_dump()))
    return result


def bests(entries: Iterable[CardioEntry]) -> list[CardioBest]:
    """The longest and the fastest entry of each kind. The first one counts when two are equal."""
    by_kind: dict[str, list[CardioEntry]] = defaultdict(list)
    for entry in sorted(
        entries, key=lambda entry: (entry.performed_on, entry.created_at, entry.id)
    ):
        by_kind[entry.kind].append(entry)
    result = []
    for kind in CardioKind:
        if not (found := by_kind.get(kind)):
            continue
        measured = [entry for entry in found if entry.distance_m is not None]
        longest = (
            max(measured, key=lambda entry: entry.distance_m or 0)
            if measured
            else max(found, key=lambda entry: entry.duration_s or 0)
        )
        timed = [entry for entry in measured if entry.duration_s is not None]
        fastest = max(
            timed,
            key=lambda entry: metres_per_second(entry.duration_s, entry.distance_m) or 0,
            default=None,
        )
        result.append(
            CardioBest(
                kind=kind,
                entries=len(found),
                longest=entry_read(longest),
                longest_by="distance" if measured else "duration",
                fastest=entry_read(fastest) if fastest else None,
            )
        )
    return result


# The same entry again, for the notebook import and the import of all data.


class CardioContent(NamedTuple):
    performed_on: date
    text: str | None
    kind: str | None
    duration_s: int | None
    distance_m: int | None


def text_key(text: str | None) -> str | None:
    return " ".join(text.casefold().split()) if text else None


@dataclass(frozen=True)
class StoredCardio:
    id: str
    content: CardioContent


def stored_cardio(session: Session, days: set[date], *, user_id: str) -> list[StoredCardio]:
    if not days:
        return []
    rows = session.scalars(
        select(CardioEntry)
        .where(CardioEntry.user_id == user_id, CardioEntry.performed_on.in_(days))
        .order_by(CardioEntry.created_at, CardioEntry.id)
    )
    return [
        StoredCardio(
            row.id,
            CardioContent(
                row.performed_on, row.original_text, row.kind, row.duration_s, row.distance_m
            ),
        )
        for row in rows
    ]


def find_same(
    contents: Sequence[CardioContent | None], stored: Sequence[StoredCardio]
) -> list[str | None]:
    """The stored entry of each content, or None. A stored entry stands for one content.

    First by the line of the notebook on the same day, which still fits after the values were
    corrected. Then by the kind, time and distance, for an entry that was typed.
    """
    waiting = list(stored)
    found: list[str | None] = [None] * len(contents)

    def by_text(content: CardioContent) -> tuple | None:
        text = text_key(content.text)
        return (content.performed_on, text) if text else None

    def by_values(content: CardioContent) -> tuple | None:
        if content.kind is None or (content.duration_s is None and content.distance_m is None):
            return None
        return content.performed_on, content.kind, content.duration_s, content.distance_m

    for key_of in (by_text, by_values):
        for index, content in enumerate(contents):
            if content is None or found[index] is not None or (key := key_of(content)) is None:
                continue
            match = next((item for item in waiting if key_of(item.content) == key), None)
            if match is not None:
                waiting.remove(match)
                found[index] = match.id
    return found


@router.get("")
def list_cardio(session: DatabaseSession, user_id: CurrentUserId) -> list[CardioRead]:
    """The owner's entries, newest first, with their pace."""
    return [entry_read(entry) for entry in owner_entries(session, user_id=user_id)]


@router.get("/summary")
def cardio_summary(
    session: DatabaseSession,
    user_id: CurrentUserId,
    kind: CardioKind | None = None,
    as_of: CalendarDate | None = None,
) -> CardioSummary:
    """The last 12 weeks, of one kind when it is given, and the best entries of every kind."""
    today = as_of or date.today()
    if today.toordinal() <= 7 * WEEKS:
        raise HTTPException(422, "Choose an as-of date with 12 calendar weeks of coverage.")
    entries = owner_entries(session, user_id=user_id)
    chosen = [entry for entry in entries if kind is None or entry.kind == kind]
    return CardioSummary(weeks=weekly(chosen, today=today, weeks=WEEKS), bests=bests(entries))


@router.post("", status_code=201)
def post_cardio(
    payload: CardioInput, session: DatabaseSession, user_id: CurrentUserId
) -> CardioRead:
    entry = CardioEntry(user_id=user_id, **payload.model_dump())
    with session.begin():
        session.add(entry)
        session.flush()
        return entry_read(entry)


@router.put("/{entry_id}")
def put_cardio(
    entry_id: UUID, payload: CardioInput, session: DatabaseSession, user_id: CurrentUserId
) -> CardioRead:
    with session.begin():
        entry = get_entry(session, entry_id, user_id=user_id)
        for field, value in payload.model_dump().items():
            setattr(entry, field, value)
        entry.updated_at = utc_now()
        session.flush()
        return entry_read(entry)


@router.delete("/{entry_id}", status_code=204)
def delete_cardio(entry_id: UUID, session: DatabaseSession, user_id: CurrentUserId) -> Response:
    with session.begin():
        session.delete(get_entry(session, entry_id, user_id=user_id))
    return Response(status_code=204)
