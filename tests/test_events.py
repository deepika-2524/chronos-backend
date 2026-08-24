from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import Base
from app.models import Event


def event_payload(entity_id: str) -> dict:
    return {"entity_id": entity_id, "event_type": "account.created", "payload": {"name": "Ada"}}


def test_create_valid_event(client):
    entity_id = str(uuid4())
    response = client.post("/events", json=event_payload(entity_id))

    assert response.status_code == 201
    body = response.json()
    assert body["entity_id"] == entity_id
    assert body["version"] == 1
    assert body["event_type"] == "account.created"
    assert body["payload"] == {"name": "Ada"}
    assert body["id"]
    assert body["timestamp"]


def test_reject_invalid_event(client):
    response = client.post("/events", json={"entity_id": "not-a-uuid", "payload": []})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"

    blank_type = client.post(
        "/events", json={"entity_id": str(uuid4()), "event_type": " ", "payload": {}}
    )
    assert blank_type.status_code == 422
    assert blank_type.json()["error"]["code"] == "validation_error"


def test_reject_invalid_event_uuid_and_payload(client):
    response = client.post(
        "/events", json={"entity_id": "not-a-uuid", "event_type": "account.created", "payload": []}
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_event_type_is_trimmed(client):
    response = client.post(
        "/events",
        json={"entity_id": str(uuid4()), "event_type": " account.created ", "payload": {}},
    )

    assert response.status_code == 201
    assert response.json()["event_type"] == "account.created"


def test_retrieve_events_in_version_order(client):
    entity_id = str(uuid4())
    first = client.post("/events", json=event_payload(entity_id)).json()
    second_data = event_payload(entity_id)
    second_data["event_type"] = "account.updated"
    second = client.post("/events", json=second_data).json()

    response = client.get(f"/events/{entity_id}")

    assert response.status_code == 200
    assert [event["id"] for event in response.json()] == [first["id"], second["id"]]
    assert [event["version"] for event in response.json()] == [1, 2]

    detail = client.get(f"/events/{entity_id}/{second['id']}")
    assert detail.status_code == 200
    assert detail.json()["event_type"] == "account.updated"


def test_retrieve_nonexistent_event(client):
    response = client.get(f"/events/{uuid4()}/{uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"error": {"code": "event_not_found", "message": "Event not found"}}


def test_entity_event_mismatch_returns_not_found(client):
    entity_id = str(uuid4())
    event = client.post("/events", json=event_payload(entity_id)).json()

    response = client.get(f"/events/{uuid4()}/{event['id']}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "event_not_found"


def test_invalid_version_is_rejected_by_database(client):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        session.add(
            Event(
                id=uuid4(),
                entity_id=uuid4(),
                event_type="account.created",
                payload={},
                timestamp=datetime.now(timezone.utc),
                version=0,
            )
        )
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
        else:
            raise AssertionError("version 0 should violate the positive-version constraint")


def test_events_cannot_be_modified(client):
    entity_id = str(uuid4())
    event = client.post("/events", json=event_payload(entity_id)).json()

    update = client.put(f"/events/{entity_id}/{event['id']}", json={"event_type": "changed"})
    patch = client.patch(f"/events/{entity_id}/{event['id']}", json={"event_type": "changed"})
    delete = client.delete(f"/events/{entity_id}/{event['id']}")

    assert update.status_code == 405
    assert patch.status_code == 405
    assert delete.status_code == 405
    assert client.get(f"/events/{entity_id}/{event['id']}").json()["event_type"] == "account.created"