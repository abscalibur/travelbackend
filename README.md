# Event Discovery API

FastAPI backend for the party/local event discovery MVP described in `specsheet.md`.

## What Is Included

- FastAPI REST API with OpenAPI docs at `/docs`
- Jinja2 web UI at `/app`
- JWT access and refresh token auth
- Users, organizer profiles, event submission, moderation, favorites, reports, analytics
- PostgreSQL + PostGIS nearby radius search
- Lightweight Google Maps marker responses for Flutter/React clients
- Alembic migrations
- Docker Compose local deployment
- Seed data for local testing and Appium-style map flows

## Prerequisites

- Docker
- Docker Compose v2

## Local Docker Setup

From the project root:

```bash
./scripts/local-docker.sh up
```

The script will:

1. Create `.env` from `.env.example` if missing.
2. Build and start the API, PostGIS database, and Redis.
3. Run Alembic migrations.
4. Seed test users and events.

Local URLs:

- API: `http://localhost:8000`
- Web UI: `http://localhost:8000/app`
- Swagger docs: `http://localhost:8000/docs`
- Health: `http://localhost:8000/health`
- Version: `http://localhost:8000/version`

If port `8000` is already in use, the script automatically tries `8001` through `8005`. You can also choose a port explicitly:

```bash
API_PORT=8010 ./scripts/local-docker.sh up
```

## Useful Script Commands

```bash
./scripts/local-docker.sh up       # build, start, migrate, seed
./scripts/local-docker.sh migrate  # run migrations only
./scripts/local-docker.sh seed     # seed local test data
./scripts/local-docker.sh logs     # follow API logs
./scripts/local-docker.sh down     # stop containers
./scripts/local-docker.sh reset    # delete DB volume and rebuild from scratch
```

## Seed Accounts

```text
Admin:     admin@example.com / AdminPassword123
User:      user@example.com / UserPassword123
Organizer: organizer@example.com / OrganizerPassword123
```

## Web UI Flow

Open `http://localhost:8000/app` after the stack starts. The UI uses the same API endpoints as any frontend client:

1. Sign in with a seed account.
2. Search nearby events from the Discover tab.
3. Select an event to favorite, unfavorite, report, track interactions, view directions, and load detail.
4. Use the Organizer tab to create an organizer profile and submit an event.
5. Use the Admin tab with the admin seed account to view stats and approve, reject, or unpublish events.

## Swagger Authorization

Open `http://localhost:8000/docs`, select **Authorize**, and enter the seed email as the username with its password. Swagger uses `/v1/auth/token` for the OAuth password form, while API clients can keep using JSON login at `/v1/auth/login`.

Seeded map test location:

```text
Koramangala, Bangalore
latitude: 12.9352
longitude: 77.6245
radius_km: 10
```

Expected seeded behavior:

- `Test Party Near User` appears within 10 km.
- `Test Party Far Away` does not appear within 10 km.
- `Expired Event` is hidden.
- `Pending Event` is hidden until admin approval.

## Basic API Flow

Login:

```bash
curl -s http://localhost:8000/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"UserPassword123"}'
```

Copy the `access_token`, then call nearby search:

```bash
curl -s http://localhost:8000/v1/events/nearby \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ACCESS_TOKEN_HERE" \
  -d '{
    "latitude": 12.9352,
    "longitude": 77.6245,
    "radius_km": 10,
    "category": ["party"],
    "limit": 50,
    "offset": 0
  }'
```

Map markers:

```bash
curl -s http://localhost:8000/v1/events/map-markers \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ACCESS_TOKEN_HERE" \
  -d '{
    "latitude": 12.9352,
    "longitude": 77.6245,
    "radius_km": 10,
    "category": ["party"]
  }'
```

Admin review:

```bash
curl -s http://localhost:8000/v1/admin/events?status=pending_review \
  -H "Authorization: Bearer ADMIN_ACCESS_TOKEN_HERE"
```

Approve event:

```bash
curl -s -X POST http://localhost:8000/v1/admin/events/EVENT_ID_HERE/approve \
  -H "Authorization: Bearer ADMIN_ACCESS_TOKEN_HERE"
```

## Main Endpoints

- `GET /health`
- `GET /version`
- `POST /v1/auth/register`
- `POST /v1/auth/login`
- `POST /v1/auth/refresh`
- `POST /v1/auth/logout`
- `GET /v1/users/me`
- `PATCH /v1/users/me`
- `GET /v1/users/me/favorites`
- `POST /v1/organizer/profile`
- `GET /v1/organizer/profile/me`
- `POST /v1/events`
- `GET /v1/events/{event_id}`
- `PATCH /v1/events/{event_id}`
- `POST /v1/events/{event_id}/cancel`
- `DELETE /v1/events/{event_id}`
- `POST /v1/events/nearby`
- `POST /v1/events/map-markers`
- `POST /v1/events/search-area`
- `GET /v1/events/{event_id}/directions`
- `POST /v1/media/upload-url`
- `POST /v1/events/{event_id}/favorite`
- `DELETE /v1/events/{event_id}/favorite`
- `POST /v1/events/{event_id}/view`
- `POST /v1/events/{event_id}/interactions`
- `POST /v1/events/{event_id}/report`
- `GET /v1/admin/events?status=pending_review`
- `POST /v1/admin/events/{event_id}/approve`
- `POST /v1/admin/events/{event_id}/reject`
- `POST /v1/admin/events/{event_id}/unpublish`
- `GET /v1/admin/stats`

## Notes For Frontend Integration

- Login is required for browsing; include `Authorization: Bearer <access_token>` on protected requests.
- Do not send or store permanent user location. Send current GPS only to nearby/map APIs.
- The backend returns `latitude`, `longitude`, `distance_meters`, `distance_text`, and Google Maps URLs.
- Use PostGIS-backed `/v1/events/nearby` and `/v1/events/map-markers` for discovery. Google Maps should render pins on the frontend.
- Poster upload is currently a signed-URL-shaped stub for local development. Replace `app/media/router.py` with Cloudflare R2, S3, or Supabase signed URL generation when object storage is ready.

## Local Development Without Docker

Docker is the recommended path because PostGIS is required. If you already have PostgreSQL + PostGIS running:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --reload
```
