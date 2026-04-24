from fastapi import APIRouter

from app.api.deps import CurrentPrincipal, DatabaseSession
from app.schemas.team import (
    TeamCreateRequest,
    TeamMemberAssignmentRequest,
    TeamResponse,
    TeamUpdateRequest,
)
from app.services.team_service import TeamService

router = APIRouter()


@router.get("", response_model=list[TeamResponse])
def list_teams(principal: CurrentPrincipal, db: DatabaseSession):
    return TeamService(db).list_teams(principal)


@router.post("", response_model=TeamResponse)
def create_team(payload: TeamCreateRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return TeamService(db).create_team(principal, payload)


@router.patch("/{team_id}", response_model=TeamResponse)
def update_team(team_id: str, payload: TeamUpdateRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return TeamService(db).update_team(principal, team_id, payload)


@router.post("/{team_id}/members", response_model=dict)
def add_member(team_id: str, payload: TeamMemberAssignmentRequest, principal: CurrentPrincipal, db: DatabaseSession):
    member = TeamService(db).add_member(principal, team_id, payload.user_id)
    return {"id": member.id, "team_id": member.team_id, "user_id": member.user_id}
