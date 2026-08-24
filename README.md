# Chronos - Time-Travel Debugger

**Current Phase: Phase 1 - Immutable Event Store**

Chronos is a backend foundation for recording an application's event history. It addresses a common debugging problem: a final state often does not explain how a system arrived there. By storing each domain event as an immutable record, later tooling can inspect the sequence of changes that produced a state.

Phase 1 focuses on a deliberately small, dependable core: append events, assign a generated ID and per-entity version, and read an entity's history in chronological version order. Advanced time-travel reconstruction, replay, branching, AI, Kafka, and distributed processing are future phases and are not implemented here.

## Current Capabilities

- Create immutable events with generated UUIDs and UTC timestamps.
- Assign positive, unique, monotonically increasing versions per entity.
- Store arbitrary JSON event payloads.
- Retrieve all events for an entity in version order.
- Retrieve one event by entity and event ID.
- Return structured validation and not-found errors.
- Run locally with SQLite or configure PostgreSQL through `DATABASE_URL`.

## Architecture

```mermaid
flowchart TD
    Client[Client]
    Routes[FastAPI Routes]
    Schemas[Pydantic Schemas]
    Service[Event Service]
    ORM[SQLAlchemy]
    Database[(PostgreSQL / SQLite)]
    Store[Immutable append-only events]

    Client --> Routes --> Schemas --> Service --> ORM --> Database
    Database --> Store
```

The service layer owns event creation and retrieval. The database enforces identity, per-entity version uniqueness, and positive versions. There are intentionally no update or delete routes.

## Technology Stack

- Python 3.11+
- FastAPI and Uvicorn
- Pydantic v2 with `pydantic-settings`
- SQLAlchemy 2
- Alembic migrations
- SQLite for local development and tests
- PostgreSQL with JSONB support for production deployments
- Pytest and HTTPX

## Database Design

The `events` table contains:

| Column | Type | Purpose |
| --- | --- | --- |
| `id` | UUID primary key | Generated event identity |
| `entity_id` | UUID | Entity whose history is being recorded |
| `event_type` | String(100) | Domain event name |
| `payload` | JSON / PostgreSQL JSONB | Event data |
| `timestamp` | Timezone-aware timestamp | UTC creation time |
| `version` | Positive integer | Per-entity ordering |

`(entity_id, version)` is unique. Indexes support entity lookups and entity-plus-timestamp queries.

## API

Only these Phase 1 routes are exposed:

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/events` | Create an event |
| `GET` | `/events/{entity_id}` | List an entity's events by version |
| `GET` | `/events/{entity_id}/{event_id}` | Retrieve one event |

### Create an event

```bash
curl -X POST http://127.0.0.1:8000/events \
  -H "Content-Type: application/json" \
  -d '{"entity_id":"550e8400-e29b-41d4-a716-446655440000","event_type":"account.created","payload":{"name":"Ada"}}'
```

```json
{
  "id": "7c1c9c1f-5f8d-4f5b-9a6d-1f4c9ec8f6d2",
  "entity_id": "550e8400-e29b-41d4-a716-446655440000",
  "event_type": "account.created",
  "payload": {"name": "Ada"},
  "timestamp": "2026-08-24T12:00:00Z",
  "version": 1
}
```

### Retrieve entity events

```bash
curl http://127.0.0.1:8000/events/550e8400-e29b-41d4-a716-446655440000
```

```json
[
  {
    "id": "7c1c9c1f-5f8d-4f5b-9a6d-1f4c9ec8f6d2",
    "entity_id": "550e8400-e29b-41d4-a716-446655440000",
    "event_type": "account.created",
    "payload": {"name": "Ada"},
    "timestamp": "2026-08-24T12:00:00Z",
    "version": 1
  }
]
```

### Retrieve one event

```bash
curl http://127.0.0.1:8000/events/550e8400-e29b-41d4-a716-446655440000/7c1c9c1f-5f8d-4f5b-9a6d-1f4c9ec8f6d2
```

Malformed UUIDs, blank or oversized event types, and invalid payloads return HTTP 422 with an `error.code` of `validation_error`. Missing events and entity/event mismatches return HTTP 404 with `event_not_found`. `PUT`, `PATCH`, and `DELETE` are not defined, so mutation attempts return HTTP 405.

## Project Structure

```text
app/
  config.py       Settings and DATABASE_URL configuration
  database.py     SQLAlchemy engine, sessions, and metadata
  main.py         FastAPI application and error handlers
  models.py       SQLAlchemy Event model and constraints
  routes.py       Phase 1 event routes
  schemas.py      Pydantic request and response schemas
  services.py     Event creation and retrieval logic
alembic/
  versions/       Versioned database migrations
tests/            Isolated API and persistence tests
```

## Setup

Requires Python 3.11 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
copy .env.example .env
```

The default `.env.example` uses SQLite:

```text
DATABASE_URL=sqlite:///./chronos.db
```

For PostgreSQL, use a SQLAlchemy URL and install the optional driver:

```text
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/chronos
```

```bash
python -m pip install -e ".[postgres]"
```

## Database Migrations

Apply the current schema with:

```bash
alembic upgrade head
```

Create a new migration after a model change with:

```bash
alembic revision --autogenerate -m "describe change"
```

The API also creates missing tables on startup for convenient local development and tests. Alembic remains the migration path for managed environments.

## Run The API

```bash
uvicorn app.main:app --reload
```

The API runs at `http://127.0.0.1:8000`. Swagger UI is available at `http://127.0.0.1:8000/docs`; the raw OpenAPI schema is at `http://127.0.0.1:8000/openapi.json`.

## Run Tests

```bash
pytest
```

Tests cover event creation, generated IDs and timestamps, validation, UUID handling, version ordering and constraints, retrieval, missing events, entity/event mismatches, and unavailable mutation methods.

## Scope

Chronos currently delivers **Phase 1 - Immutable Event Store** only. State reconstruction, time-travel queries, replay, AI assistance, Kafka integration, distributed processing, snapshots, and what-if branching are reserved for future phases.