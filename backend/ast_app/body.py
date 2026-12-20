"""Body measurements: dated body mass in kg and optional circumferences in cm.

Analytics match a training date to the latest body-mass measurement on or before that date and
no older than ``Settings.body_mass_max_age_days`` (30 by default). Without such a measurement,
body-mass-dependent results report missing data instead of zero.
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ast_app.database import get_session
from ast_app.identity import CurrentUserId
from ast_app.models import BodyMeasurement, utc_now
from ast_app.schemas import BodyMeasurementInput, BodyMeasurementRead

router = APIRouter(prefix="/body-measurements", tags=["Body measurements"])
DatabaseSession = Annotated[Session, Depends(get_session)]


def get_measurement(session: Session, measurement_id: UUID, *, user_id: str) -> BodyMeasurement:
    measurement = session.scalar(
        select(BodyMeasurement).where(
            BodyMeasurement.id == str(measurement_id), BodyMeasurement.user_id == user_id
        )
    )
    if measurement is None:
        raise HTTPException(404, "Body measurement not found.")
    return measurement


def apply_measurement(
    session: Session, measurement: BodyMeasurement, payload: BodyMeasurementInput
) -> None:
    duplicate = session.scalar(
        select(BodyMeasurement.id).where(
            BodyMeasurement.user_id == measurement.user_id,
            BodyMeasurement.measured_on == payload.measured_on,
        )
    )
    if duplicate is not None and duplicate != measurement.id:
        raise HTTPException(409, "A body measurement for this date already exists.")
    for field, value in payload.model_dump().items():
        setattr(measurement, field, value)


def list_measurement_entities(session: Session, *, user_id: str) -> list[BodyMeasurement]:
    return list(
        session.scalars(
            select(BodyMeasurement)
            .where(BodyMeasurement.user_id == user_id)
            .order_by(BodyMeasurement.measured_on.desc())
        )
    )


@router.get("")
def list_measurements(
    session: DatabaseSession, user_id: CurrentUserId
) -> list[BodyMeasurementRead]:
    """Measurements of the current owner, newest training date first."""
    return [
        BodyMeasurementRead.model_validate(row)
        for row in list_measurement_entities(session, user_id=user_id)
    ]


@router.post("", status_code=201)
def post_measurement(
    payload: BodyMeasurementInput, session: DatabaseSession, user_id: CurrentUserId
) -> BodyMeasurementRead:
    measurement = BodyMeasurement(user_id=user_id)
    apply_measurement(session, measurement, payload)
    session.add(measurement)
    session.flush()
    result = BodyMeasurementRead.model_validate(measurement)
    session.commit()
    return result


@router.get("/{measurement_id}")
def read_measurement(
    measurement_id: UUID, session: DatabaseSession, user_id: CurrentUserId
) -> BodyMeasurementRead:
    return BodyMeasurementRead.model_validate(
        get_measurement(session, measurement_id, user_id=user_id)
    )


@router.put("/{measurement_id}")
def put_measurement(
    measurement_id: UUID,
    payload: BodyMeasurementInput,
    session: DatabaseSession,
    user_id: CurrentUserId,
) -> BodyMeasurementRead:
    measurement = get_measurement(session, measurement_id, user_id=user_id)
    apply_measurement(session, measurement, payload)
    measurement.updated_at = utc_now()
    session.flush()
    result = BodyMeasurementRead.model_validate(measurement)
    session.commit()
    return result


@router.delete("/{measurement_id}", status_code=204)
def delete_measurement(
    measurement_id: UUID, session: DatabaseSession, user_id: CurrentUserId
) -> Response:
    session.delete(get_measurement(session, measurement_id, user_id=user_id))
    session.commit()
    return Response(status_code=204)
