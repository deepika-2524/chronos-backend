from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Event
from app.schemas import EventCreate


class EventNotFoundError(Exception):
    pass


def create_event(session: Session, event_data: EventCreate) -> Event:
    latest_version = session.scalar(
        select(func.max(Event.version)).where(Event.entity_id == event_data.entity_id)
    )
    event = Event(
        id=uuid4(),
        entity_id=event_data.entity_id,
        event_type=event_data.event_type,
        payload=event_data.payload,
        timestamp=datetime.now(timezone.utc),
        version=(latest_version or 0) + 1,
    )
    session.add(event)
    session.commit()
    session.refresh(event)
    return event


def list_events(session: Session, entity_id: UUID) -> list[Event]:
    return list(
        session.scalars(
            select(Event)
            .where(Event.entity_id == entity_id)
            .order_by(Event.version.asc(), Event.timestamp.asc())
        )
    )


def get_event(session: Session, entity_id: UUID, event_id: UUID) -> Event:
    event = session.scalar(
        select(Event).where(Event.entity_id == entity_id, Event.id == event_id)
    )
    if event is None:
        raise EventNotFoundError
    return event