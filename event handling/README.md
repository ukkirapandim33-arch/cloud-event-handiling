# Cloud-Based Event Handling System

A microservices-based event processing pipeline built with Python (FastAPI), Redis (Message Queue), PostgreSQL (Database), SQLAlchemy, and Docker Compose.

---

## Architecture Overview (Phase 1)

1. **Producer API (FastAPI)**: Ingests event payloads via `POST /events`, validates structure, records event metadata into PostgreSQL with `pending` status, and pushes events into the Redis queue.
2. **Consumer Worker (Python Worker)**: Continuously listens to the Redis queue (`BRPOP`), processes events asynchronously, and updates event records in PostgreSQL to `processed` status with a `processed_at` timestamp.
3. **Database (PostgreSQL)**: Stores event metadata and status (`pending`, `processed`, `failed`).
4. **Message Queue (Redis)**: Enables pub/sub queueing between Producer and Consumer.

---

## Quickstart & Deployment

### 1. Build and Start Services
```bash
docker-compose up -d --build
```

### 2. Verify Health
```bash
curl http://localhost:8000/health
```

Expected Response:
```json
{
  "status": "healthy",
  "postgres": "ok",
  "redis": "ok"
}
```

### 3. Send a Test Event
```bash
curl -X POST "http://localhost:8000/events" \
  -H "Content-Type: application/json" \
  -d '{"source": "auth", "type": "user_login", "data": {"user_id": 101, "ip": "192.168.1.1"}}'
```

### 4. Fetch Event Details & Status
```bash
curl http://localhost:8000/events/<EVENT_ID>
```

---

## Project Structure
```
.
├── app/
│   ├── __init__.py
│   ├── api.py           # FastAPI Producer API
│   ├── config.py        # Environment Configuration
│   ├── database.py     # SQLAlchemy DB connection & init
│   ├── models.py       # SQLAlchemy Event model
│   ├── redis_client.py # Redis queue helper
│   ├── schemas.py      # Pydantic validation schemas
│   └── worker.py       # Background Queue Consumer Worker
├── Dockerfile           # App Dockerfile
├── docker-compose.yml   # Multi-container orchestration
├── requirements.txt     # Python dependencies
├── .env                 # Environment variables
└── README.md
```
