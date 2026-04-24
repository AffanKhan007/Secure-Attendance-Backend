from fastapi import APIRouter, Query

from app.api.deps import CurrentPrincipal, DatabaseSession
from app.schemas.holiday import HolidayCreateRequest, HolidayResponse, HolidayUpdateRequest
from app.services.holiday_service import HolidayService

router = APIRouter()


@router.get("", response_model=list[HolidayResponse])
def list_holidays(
    principal: CurrentPrincipal,
    db: DatabaseSession,
    organization_id: str | None = Query(default=None),
):
    return HolidayService(db).list_holidays(principal, organization_id)


@router.post("", response_model=HolidayResponse)
def create_holiday(payload: HolidayCreateRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return HolidayService(db).create_holiday(principal, payload)


@router.patch("/{holiday_id}", response_model=HolidayResponse)
def update_holiday(
    holiday_id: str,
    payload: HolidayUpdateRequest,
    principal: CurrentPrincipal,
    db: DatabaseSession,
):
    return HolidayService(db).update_holiday(principal, holiday_id, payload)
