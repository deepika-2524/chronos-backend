from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import EventCreate, EventResponse
from app.services import create_event, get_event, list_events

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event_endpoint(event_data: EventCreate, session: Session = Depends(get_db)) -> EventResponse:
    return create_event(session, event_data)


@router.get("/{entity_id}", response_model=list[EventResponse])
def list_events_endpoint(entity_id: UUID, session: Session = Depends(get_db)) -> list[EventResponse]:
    return list_events(session, entity_id)


@router.get("/{entity_id}/{event_id}", response_model=EventResponse)
def get_event_endpoint(
    entity_id: UUID, event_id: UUID, session: Session = Depends(get_db)
) -> EventResponse:
    return get_event(session, entity_id, event_id)