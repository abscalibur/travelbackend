# Party / Local Event Discovery App — Backend Spec Sheet

**Version:** MVP v1.0  
**Prepared for:** Ambuj Bansal  
**Date:** 2026-06-09  
**Target clients:** Flutter mobile app first, React web app later  
**Backend style:** REST API-first backend with map-ready location responses

---

## 1. Product Overview

The app lets users discover nearby parties and local events based on their current location. Event creators or organizers can submit events with a poster, name, description, venue, address, date/time, and geolocation. Events submitted by organizers require admin approval before they appear to users.

When a logged-in user opens the app, the frontend asks for location permission. The frontend sends the current latitude and longitude to the backend. The backend searches for approved and active events within a selected radius and returns event cards and map marker data. The frontend then displays those events in list view or directly on a Google Map with pins.

The backend should be built in a way that supports:

- Flutter mobile app
- React web app later
- Google Maps integration
- Appium testing for mobile app flows
- Admin/organizer event submission
- Event moderation
- Event analytics
- Future monetization through featured listings or paid promotions

---

## 2. Final MVP Decisions

| Area | Decision |
|---|---|
| App scope | Start with parties, later expand to all local events |
| Event creation | Any user/organizer can submit; admin approves |
| Login | Email + password first |
| User location storage | Do not store user location permanently |
| Default radius | 10 km default, user-selectable |
| Event expiry | Hide automatically after `end_at` |
| Poster upload | Admin and organizers can upload posters |
| Event approval | Admin-created events can go live directly; organizer-created events need approval |
| Google Maps | Frontend renders map; backend returns coordinates and markers |
| Monetization | Discovery first; keep featured listing fields ready |
| Event details | Poster, name, description, location, distance, entry fee, directions, share |
| Admin panel | Not in MVP; use API/Postman initially |
| Analytics | Views, direction clicks, favorites |
| Guest browsing | No; login required |

---

## 3. Recommended Tech Stack

| Layer | Recommendation | Reason |
|---|---|---|
| Backend framework | FastAPI | Fast, Python-based, automatic OpenAPI docs |
| Database | PostgreSQL | Reliable relational database |
| Geo search | PostGIS | Efficient nearby-radius queries |
| ORM | SQLAlchemy 2.x | Mature and flexible |
| Migration tool | Alembic | Safe database versioning |
| Auth | JWT access + refresh tokens | Works well for mobile and web |
| File storage | Cloudflare R2 / AWS S3 / Supabase Storage | Store event posters outside app server |
| Cache | Redis, optional | Later for rate limits, hot map queries, sessions |
| Background jobs | Celery / RQ / FastAPI background tasks | Later for thumbnails, notifications, cleanup |
| API docs | OpenAPI / Swagger | Built into FastAPI |
| Deployment | Docker | Portable across VPS, Cloud Run, Render, Railway |
| Testing | Pytest + Postman/Bruno + Appium | Backend + mobile flow verification |

---

## 4. High-Level Architecture

```text
Flutter App / React App
        |
        | REST API calls
        v
FastAPI Backend
        |
        | SQLAlchemy
        v
PostgreSQL + PostGIS
        |
        | Stores event geolocation and metadata
        v
Nearby event search

Poster Upload Flow:
Frontend -> Backend gets signed upload URL -> Object Storage -> Backend stores file URL

Map Flow:
Frontend gets user GPS -> Backend returns event markers -> Frontend renders Google Map pins
```

---

## 5. Core Backend Modules

### 5.1 Auth Module

Responsible for:

- User registration
- User login
- JWT access token generation
- JWT refresh token generation
- Logout
- Password hashing
- Password reset later
- Email verification later

---

### 5.2 User Module

Responsible for:

- User profile
- User role
- Account status
- Organizer eligibility
- User favorites

Important MVP decision: user location is not stored permanently. Location is only sent to nearby search APIs when needed.

---

### 5.3 Event Module

Responsible for:

- Event creation
- Event update
- Event deletion/soft deletion
- Event approval
- Event publishing
- Event expiry
- Event details
- Event list/search

---

### 5.4 Geo Search Module

Responsible for:

- Radius-based nearby event search
- Map marker search
- Distance calculation
- Sorting by distance
- Optional future support for bounding-box map search

---

### 5.5 Media Module

Responsible for:

- Poster upload URL generation
- Poster URL storage
- File metadata
- Thumbnail generation later
- File validation

---

### 5.6 Analytics Module

Responsible for:

- Event views
- Direction clicks
- Favorites
- Share events later
- Poster clicks later

---

### 5.7 Admin / Moderation Module

Responsible for:

- Event approval
- Event rejection
- Report review
- Manual publish/unpublish
- Organizer verification later

---

## 6. User Roles

| Role | Description | Permissions |
|---|---|---|
| user | Normal logged-in user | Browse events, view details, favorite, report |
| organizer | Can submit events | Submit events, upload posters, edit own draft/pending events |
| admin | Platform owner/admin | Approve, reject, publish, unpublish, delete events |

MVP simplification:

- Users can register normally.
- Users may submit events as organizers.
- Submitted events go to `pending_review`.
- Admin can approve or reject through API/Postman initially.

---

## 7. Database Model Design

## 7.1 users

Stores app users.

| Field | Type | Required | Notes |
|---|---|---|---|
| id | UUID | Yes | Primary key |
| email | varchar | Yes | Unique |
| password_hash | text | Yes | Never store raw password |
| full_name | varchar | No | User display name |
| avatar_url | text | No | Optional |
| role | enum | Yes | `user`, `organizer`, `admin` |
| is_active | boolean | Yes | Default true |
| is_verified | boolean | Yes | Default false |
| created_at | timestamp | Yes | Auto |
| updated_at | timestamp | Yes | Auto |

Notes:

- Do not store permanent user location in MVP.
- Email/password is MVP auth method.
- Phone login, Google login, and Apple login can be added later.

---

## 7.2 organizer_profiles

Stores extra organizer details.

| Field | Type | Required | Notes |
|---|---|---|---|
| id | UUID | Yes | Primary key |
| user_id | UUID | Yes | FK to users |
| display_name | varchar | Yes | Brand/organizer name |
| bio | text | No | Organizer description |
| contact_email | varchar | No | Public or admin contact |
| contact_phone | varchar | No | Optional |
| instagram_url | text | No | Optional |
| website_url | text | No | Optional |
| is_verified | boolean | Yes | Default false |
| created_at | timestamp | Yes | Auto |
| updated_at | timestamp | Yes | Auto |

---

## 7.3 events

Main event table.

| Field | Type | Required | Notes |
|---|---|---|---|
| id | UUID | Yes | Primary key |
| name | varchar | Yes | Event name |
| slug | varchar | Yes | Unique readable identifier |
| description | text | Yes | Full event description |
| short_description | varchar | No | For cards/map preview |
| category | enum | Yes | `party`, `concert`, `festival`, `meetup`, `workshop`, `other` |
| status | enum | Yes | `draft`, `pending_review`, `published`, `cancelled`, `expired`, `rejected` |
| start_at | timestamptz | Yes | Event start time |
| end_at | timestamptz | Yes | Event end time |
| timezone | varchar | Yes | Example: `Asia/Kolkata` |
| poster_url | text | Yes | Main poster URL |
| thumbnail_url | text | No | Optimized image URL |
| organizer_id | UUID | Yes | FK to users or organizer_profiles |
| venue_name | varchar | Yes | Venue name |
| address_line | text | Yes | Human-readable address |
| city | varchar | Yes | City |
| state | varchar | No | State |
| country | varchar | Yes | Country |
| postal_code | varchar | No | Optional |
| latitude | decimal | Yes | Event latitude |
| longitude | decimal | Yes | Event longitude |
| geo_point | geography(Point, 4326) | Yes | PostGIS geolocation |
| google_place_id | varchar | No | Future Google Places integration |
| external_maps_url | text | No | Optional map URL |
| entry_fee | decimal | No | Optional |
| currency | varchar | No | Example: `INR` |
| min_age | integer | No | Example: 18 or 21 |
| capacity | integer | No | Optional |
| tags | text[] | No | Example: `DJ`, `rooftop`, `techno` |
| is_featured | boolean | Yes | Default false |
| priority_score | integer | Yes | Default 0 |
| created_by_user_id | UUID | Yes | User who submitted the event |
| approved_by_user_id | UUID | No | Admin who approved |
| approved_at | timestamptz | No | Approval time |
| rejection_reason | text | No | If rejected |
| created_at | timestamptz | Yes | Auto |
| updated_at | timestamptz | Yes | Auto |
| published_at | timestamptz | No | Publish time |

MVP recommendation:

- Keep venue fields directly inside `events` table.
- Later, if many events happen at the same venue, create a separate `venues` table.

---

## 7.4 event_media

Optional for MVP, useful later for gallery images.

| Field | Type | Required | Notes |
|---|---|---|---|
| id | UUID | Yes | Primary key |
| event_id | UUID | Yes | FK to events |
| media_type | enum | Yes | `poster`, `gallery`, `video` |
| file_url | text | Yes | Public/CDN URL |
| thumbnail_url | text | No | Optional |
| storage_key | text | Yes | Object storage key |
| sort_order | integer | Yes | Default 0 |
| created_at | timestamptz | Yes | Auto |

MVP simplification:

- Use `poster_url` and `thumbnail_url` directly in `events` first.
- Add `event_media` when multiple images are needed.

---

## 7.5 favorite_events

Stores user favorites.

| Field | Type | Required | Notes |
|---|---|---|---|
| id | UUID | Yes | Primary key |
| user_id | UUID | Yes | FK to users |
| event_id | UUID | Yes | FK to events |
| created_at | timestamptz | Yes | Auto |

Unique constraint:

```sql
UNIQUE (user_id, event_id)
```

---

## 7.6 event_views

Tracks event views.

| Field | Type | Required | Notes |
|---|---|---|---|
| id | UUID | Yes | Primary key |
| event_id | UUID | Yes | FK to events |
| user_id | UUID | Yes | FK to users because login is required |
| source | enum | No | `list`, `map`, `search`, `share` |
| viewed_at | timestamptz | Yes | Auto |

Do not store user latitude/longitude in analytics for MVP unless absolutely needed.

---

## 7.7 event_interactions

Tracks clicks and user actions.

| Field | Type | Required | Notes |
|---|---|---|---|
| id | UUID | Yes | Primary key |
| event_id | UUID | Yes | FK to events |
| user_id | UUID | Yes | FK to users |
| interaction_type | enum | Yes | `view`, `favorite`, `unfavorite`, `direction_click`, `share`, `report` |
| metadata | jsonb | No | Flexible extra data |
| created_at | timestamptz | Yes | Auto |

---

## 7.8 reported_events

Allows users to report fake or incorrect events.

| Field | Type | Required | Notes |
|---|---|---|---|
| id | UUID | Yes | Primary key |
| event_id | UUID | Yes | FK to events |
| user_id | UUID | Yes | FK to users |
| reason | enum | Yes | `fake`, `offensive`, `wrong_location`, `expired`, `spam`, `other` |
| message | text | No | User report details |
| status | enum | Yes | `open`, `reviewed`, `resolved`, `dismissed` |
| created_at | timestamptz | Yes | Auto |
| updated_at | timestamptz | Yes | Auto |

---

## 8. Entity Relationship Diagram

```mermaid
erDiagram
    users ||--o| organizer_profiles : has
    users ||--o{ events : submits
    users ||--o{ favorite_events : favorites
    users ||--o{ event_views : views
    users ||--o{ event_interactions : interacts
    users ||--o{ reported_events : reports

    events ||--o{ event_media : has
    events ||--o{ favorite_events : favorited_by
    events ||--o{ event_views : viewed_by
    events ||--o{ event_interactions : tracked_by
    events ||--o{ reported_events : reported_by
```

---

## 9. Enums

### user_role

```text
user
organizer
admin
```

### event_category

```text
party
concert
festival
meetup
workshop
other
```

### event_status

```text
draft
pending_review
published
cancelled
expired
rejected
```

### interaction_type

```text
view
favorite
unfavorite
direction_click
share
report
poster_click
```

### report_reason

```text
fake
offensive
wrong_location
expired
spam
other
```

### report_status

```text
open
reviewed
resolved
dismissed
```

---

## 10. Important Database Indexes

```sql
CREATE INDEX idx_events_geo_point
ON events
USING GIST (geo_point);

CREATE INDEX idx_events_status_start_at
ON events (status, start_at);

CREATE INDEX idx_events_city
ON events (city);

CREATE INDEX idx_events_category
ON events (category);

CREATE INDEX idx_events_featured_priority
ON events (is_featured, priority_score);

CREATE INDEX idx_event_views_event_id
ON event_views (event_id);

CREATE INDEX idx_event_interactions_event_id
ON event_interactions (event_id);

CREATE INDEX idx_favorite_events_user_id
ON favorite_events (user_id);
```

---

## 11. Nearby Search Logic

Nearby search should be handled by PostGIS, not Google Maps.

Google Maps is for:

- Rendering the map on frontend
- Showing pins
- Drawing radius circle
- Opening directions
- Later: venue autocomplete and place selection

PostGIS is for:

- Finding events within radius
- Calculating distance
- Sorting nearest first

Example SQL concept:

```sql
SELECT *,
       ST_Distance(
         geo_point,
         ST_SetSRID(ST_MakePoint(:longitude, :latitude), 4326)::geography
       ) AS distance_meters
FROM events
WHERE status = 'published'
  AND end_at >= NOW()
  AND ST_DWithin(
    geo_point,
    ST_SetSRID(ST_MakePoint(:longitude, :latitude), 4326)::geography,
    :radius_meters
  )
ORDER BY
  is_featured DESC,
  priority_score DESC,
  distance_meters ASC
LIMIT :limit
OFFSET :offset;
```

---

## 12. API Base

Example base URL:

```text
https://api.yourapp.com/v1
```

All protected APIs require:

```http
Authorization: Bearer <access_token>
```

---

# 13. API Specification

## 13.1 Health APIs

### Health Check

```http
GET /health
```

Response:

```json
{
  "status": "ok"
}
```

### Version

```http
GET /version
```

Response:

```json
{
  "app": "event-discovery-api",
  "version": "1.0.0",
  "environment": "production"
}
```

---

## 13.2 Auth APIs

### Register

```http
POST /auth/register
```

Request:

```json
{
  "email": "user@example.com",
  "password": "StrongPassword123",
  "full_name": "Ambuj Bansal"
}
```

Response:

```json
{
  "user": {
    "id": "uuid",
    "email": "user@example.com",
    "full_name": "Ambuj Bansal",
    "role": "user"
  },
  "access_token": "jwt_access_token",
  "refresh_token": "jwt_refresh_token"
}
```

---

### Login

```http
POST /auth/login
```

Request:

```json
{
  "email": "user@example.com",
  "password": "StrongPassword123"
}
```

Response:

```json
{
  "access_token": "jwt_access_token",
  "refresh_token": "jwt_refresh_token",
  "user": {
    "id": "uuid",
    "email": "user@example.com",
    "role": "user"
  }
}
```

---

### Refresh Token

```http
POST /auth/refresh
```

Request:

```json
{
  "refresh_token": "jwt_refresh_token"
}
```

Response:

```json
{
  "access_token": "new_jwt_access_token"
}
```

---

### Logout

```http
POST /auth/logout
```

Response:

```json
{
  "message": "Logged out successfully"
}
```

---

## 13.3 User APIs

### Get Current User

```http
GET /users/me
```

Response:

```json
{
  "id": "uuid",
  "email": "user@example.com",
  "full_name": "Ambuj Bansal",
  "role": "user",
  "is_verified": false,
  "created_at": "2026-06-09T10:00:00+05:30"
}
```

---

### Update Current User

```http
PATCH /users/me
```

Request:

```json
{
  "full_name": "Ambuj Bansal",
  "avatar_url": "https://cdn.example.com/avatar.jpg"
}
```

Response:

```json
{
  "message": "Profile updated successfully"
}
```

---

## 13.4 Organizer APIs

### Create Organizer Profile

```http
POST /organizer/profile
```

Request:

```json
{
  "display_name": "Neon Events",
  "bio": "Curated party and nightlife events in Bangalore.",
  "contact_email": "events@example.com",
  "instagram_url": "https://instagram.com/neonevents"
}
```

Response:

```json
{
  "id": "organizer_profile_uuid",
  "message": "Organizer profile created successfully",
  "is_verified": false
}
```

---

### Get My Organizer Profile

```http
GET /organizer/profile/me
```

---

## 13.5 Event APIs

### Submit Event

Organizer/user submits an event. Event goes to `pending_review`.

```http
POST /events
```

Request:

```json
{
  "name": "Neon Friday Night",
  "description": "A rooftop party with live DJ and food stalls.",
  "short_description": "Rooftop DJ night near Indiranagar.",
  "category": "party",
  "start_at": "2026-06-20T20:00:00+05:30",
  "end_at": "2026-06-21T01:00:00+05:30",
  "timezone": "Asia/Kolkata",
  "poster_url": "https://cdn.example.com/posters/neon-friday.jpg",
  "thumbnail_url": "https://cdn.example.com/posters/neon-friday-thumb.jpg",
  "venue_name": "Skyline Rooftop",
  "address_line": "100 Feet Road, Indiranagar",
  "city": "Bangalore",
  "state": "Karnataka",
  "country": "India",
  "postal_code": "560038",
  "latitude": 12.9784,
  "longitude": 77.6408,
  "entry_fee": 999,
  "currency": "INR",
  "min_age": 21,
  "tags": ["DJ", "rooftop", "nightlife"]
}
```

Response:

```json
{
  "id": "event_uuid",
  "status": "pending_review",
  "message": "Event submitted for review"
}
```

---

### Get Event Details

```http
GET /events/{event_id}
```

Optional query parameters:

```text
?latitude=12.9352&longitude=77.6245
```

Response:

```json
{
  "id": "event_uuid",
  "name": "Neon Friday Night",
  "description": "A rooftop party with live DJ and food stalls.",
  "short_description": "Rooftop DJ night near Indiranagar.",
  "category": "party",
  "status": "published",
  "poster_url": "https://cdn.example.com/posters/neon-friday.jpg",
  "thumbnail_url": "https://cdn.example.com/posters/neon-friday-thumb.jpg",
  "venue": {
    "name": "Skyline Rooftop",
    "address_line": "100 Feet Road, Indiranagar",
    "city": "Bangalore",
    "state": "Karnataka",
    "country": "India",
    "latitude": 12.9784,
    "longitude": 77.6408
  },
  "timing": {
    "start_at": "2026-06-20T20:00:00+05:30",
    "end_at": "2026-06-21T01:00:00+05:30",
    "timezone": "Asia/Kolkata"
  },
  "pricing": {
    "entry_fee": 999,
    "currency": "INR"
  },
  "distance": {
    "meters": 2200,
    "text": "2.2 km"
  },
  "links": {
    "directions": "https://www.google.com/maps/dir/?api=1&destination=12.9784,77.6408",
    "share": "https://yourapp.com/events/neon-friday-night"
  }
}
```

---

### Update Event

Only event owner or admin can update. Published events may require admin approval after major edits.

```http
PATCH /events/{event_id}
```

---

### Cancel Event

```http
POST /events/{event_id}/cancel
```

Response:

```json
{
  "message": "Event cancelled successfully"
}
```

---

### Delete Event

Soft delete recommended.

```http
DELETE /events/{event_id}
```

Response:

```json
{
  "message": "Event deleted successfully"
}
```

---

## 13.6 Nearby and Map APIs

### Nearby Events

Used for list view and event cards.

```http
POST /events/nearby
```

Request:

```json
{
  "latitude": 12.9352,
  "longitude": 77.6245,
  "radius_km": 10,
  "category": ["party", "concert", "festival"],
  "start_date": "2026-06-09",
  "end_date": "2026-06-30",
  "limit": 50,
  "offset": 0
}
```

Response:

```json
{
  "query": {
    "latitude": 12.9352,
    "longitude": 77.6245,
    "radius_km": 10
  },
  "events": [
    {
      "id": "event_uuid",
      "name": "Neon Friday Night",
      "short_description": "Rooftop DJ night near Indiranagar.",
      "category": "party",
      "poster_url": "https://cdn.example.com/posters/neon-friday.jpg",
      "thumbnail_url": "https://cdn.example.com/posters/neon-friday-thumb.jpg",
      "venue_name": "Skyline Rooftop",
      "address_line": "100 Feet Road, Indiranagar",
      "city": "Bangalore",
      "latitude": 12.9784,
      "longitude": 77.6408,
      "distance_meters": 2200,
      "distance_text": "2.2 km",
      "start_at": "2026-06-20T20:00:00+05:30",
      "end_at": "2026-06-21T01:00:00+05:30",
      "maps_url": "https://www.google.com/maps/search/?api=1&query=12.9784,77.6408"
    }
  ],
  "pagination": {
    "limit": 50,
    "offset": 0,
    "has_more": false
  }
}
```

---

### Map Markers

Used for the map screen. This response should be lightweight.

```http
POST /events/map-markers
```

Request:

```json
{
  "latitude": 12.9352,
  "longitude": 77.6245,
  "radius_km": 10,
  "category": ["party", "concert"],
  "date": "2026-06-20"
}
```

Response:

```json
{
  "center": {
    "latitude": 12.9352,
    "longitude": 77.6245
  },
  "radius_km": 10,
  "markers": [
    {
      "id": "event_uuid",
      "type": "event",
      "title": "Neon Friday Night",
      "latitude": 12.9784,
      "longitude": 77.6408,
      "category": "party",
      "thumbnail_url": "https://cdn.example.com/posters/neon-friday-thumb.jpg",
      "distance_meters": 2200,
      "distance_text": "2.2 km",
      "start_at": "2026-06-20T20:00:00+05:30"
    }
  ]
}
```

Frontend behavior:

- Center map on `center`.
- Draw radius circle using `radius_km`.
- Draw one marker per item in `markers`.
- When marker is tapped, show bottom event card.
- When card is tapped, call `GET /events/{event_id}`.

---

### Search This Area

Used when user drags the map and taps `Search this area`.

```http
POST /events/search-area
```

Request:

```json
{
  "north_east": {
    "latitude": 13.0500,
    "longitude": 77.7500
  },
  "south_west": {
    "latitude": 12.8500,
    "longitude": 77.5000
  },
  "category": ["party", "concert"],
  "date": "2026-06-20"
}
```

Response:

```json
{
  "markers": [
    {
      "id": "event_uuid",
      "title": "Neon Friday Night",
      "latitude": 12.9784,
      "longitude": 77.6408,
      "category": "party",
      "thumbnail_url": "https://cdn.example.com/thumb.jpg"
    }
  ]
}
```

This API is optional for MVP but very useful once map dragging is added.

---

### Get Directions URL

```http
GET /events/{event_id}/directions
```

Optional query:

```text
?from_latitude=12.9352&from_longitude=77.6245
```

Response:

```json
{
  "event_id": "event_uuid",
  "destination": {
    "latitude": 12.9784,
    "longitude": 77.6408,
    "name": "Skyline Rooftop"
  },
  "google_maps_url": "https://www.google.com/maps/dir/?api=1&destination=12.9784,77.6408"
}
```

---

## 13.7 Media APIs

### Create Upload URL

```http
POST /media/upload-url
```

Request:

```json
{
  "file_name": "poster.jpg",
  "content_type": "image/jpeg",
  "purpose": "event_poster"
}
```

Response:

```json
{
  "upload_url": "https://storage.example.com/signed-upload-url",
  "file_url": "https://cdn.example.com/posters/poster.jpg",
  "storage_key": "posters/uuid/poster.jpg"
}
```

Recommended poster upload flow:

1. Frontend asks backend for signed upload URL.
2. Backend creates signed upload URL.
3. Frontend uploads image directly to object storage.
4. Frontend sends `file_url` in event creation API.
5. Backend stores the poster URL.
6. Later background job creates thumbnail.

---

## 13.8 Favorites APIs

### Add Favorite

```http
POST /events/{event_id}/favorite
```

Response:

```json
{
  "message": "Event added to favorites"
}
```

---

### Remove Favorite

```http
DELETE /events/{event_id}/favorite
```

Response:

```json
{
  "message": "Event removed from favorites"
}
```

---

### My Favorites

```http
GET /users/me/favorites
```

Response:

```json
{
  "events": []
}
```

---

## 13.9 Analytics APIs

### Track Event View

```http
POST /events/{event_id}/view
```

Request:

```json
{
  "source": "map"
}
```

Response:

```json
{
  "message": "View tracked"
}
```

---

### Track Event Interaction

```http
POST /events/{event_id}/interactions
```

Request:

```json
{
  "interaction_type": "direction_click",
  "metadata": {
    "source": "event_detail_page"
  }
}
```

Response:

```json
{
  "message": "Interaction tracked"
}
```

---

## 13.10 Report APIs

### Report Event

```http
POST /events/{event_id}/report
```

Request:

```json
{
  "reason": "wrong_location",
  "message": "The event pin seems to be at the wrong venue."
}
```

Response:

```json
{
  "message": "Report submitted"
}
```

---

## 13.11 Admin APIs

Admin panel is not part of MVP, but APIs should exist so they can be used from Postman, Swagger, or Bruno.

### List Events for Review

```http
GET /admin/events?status=pending_review
```

Response:

```json
{
  "events": []
}
```

---

### Approve Event

```http
POST /admin/events/{event_id}/approve
```

Response:

```json
{
  "message": "Event approved and published"
}
```

---

### Reject Event

```http
POST /admin/events/{event_id}/reject
```

Request:

```json
{
  "reason": "Poster is unclear or location is invalid."
}
```

Response:

```json
{
  "message": "Event rejected"
}
```

---

### Unpublish Event

```http
POST /admin/events/{event_id}/unpublish
```

Response:

```json
{
  "message": "Event unpublished"
}
```

---

### Admin Stats

```http
GET /admin/stats
```

Response:

```json
{
  "total_events": 120,
  "published_events": 80,
  "pending_events": 10,
  "total_users": 5000,
  "event_views_today": 900,
  "direction_clicks_today": 320,
  "favorites_today": 100
}
```

---

## 14. Google Maps Integration Plan

## 14.1 Backend Responsibilities

The backend should:

- Store latitude and longitude for every event.
- Store human-readable venue and address data.
- Use PostGIS to search events within a radius.
- Return lightweight marker JSON for map screens.
- Return detailed event JSON for event details screen.
- Return Google Maps directions URL.
- Track direction click analytics.

The backend should not:

- Render the map.
- Call Google Maps API for every nearby search.
- Store permanent user movement history.

---

## 14.2 Frontend Responsibilities

The Flutter/React frontend should:

- Ask for location permission.
- Get current device GPS location.
- Send latitude and longitude to backend.
- Render Google Map.
- Draw user location.
- Draw radius circle.
- Draw event pins.
- Show bottom sheet when user taps a marker.
- Open full event details page.
- Open Google Maps direction URL.

---

## 14.3 Map Screen Flow

```text
1. User logs in.
2. App asks for location permission.
3. App gets current latitude and longitude.
4. App calls POST /events/map-markers.
5. Backend returns marker list.
6. App centers Google Map on user location.
7. App draws radius circle.
8. App draws one marker for each event.
9. User taps marker.
10. App opens bottom sheet preview.
11. User taps card.
12. App calls GET /events/{event_id}.
13. User taps directions.
14. App calls tracking API and opens Google Maps URL.
```

---

## 14.4 Flutter Map Data Shape

Frontend can maintain this state:

```dart
Set<Marker> eventMarkers = {};
Set<Circle> radiusCircles = {};
LatLng userLocation = LatLng(12.9352, 77.6245);
double radiusMeters = 10000;
```

Conceptual map widget:

```dart
GoogleMap(
  initialCameraPosition: CameraPosition(
    target: userLocation,
    zoom: 12,
  ),
  myLocationEnabled: true,
  myLocationButtonEnabled: true,
  markers: eventMarkers,
  circles: radiusCircles,
)
```

Radius circle:

```dart
Circle(
  circleId: CircleId("search_radius"),
  center: userLocation,
  radius: radiusMeters,
)
```

Event marker:

```dart
Marker(
  markerId: MarkerId(event.id),
  position: LatLng(event.latitude, event.longitude),
  infoWindow: InfoWindow(
    title: event.name,
    snippet: event.distanceText,
  ),
  onTap: () {
    // Open event preview bottom sheet
  },
)
```

---

## 14.5 Recommended Map UX

Map screen should include:

- Top search bar or city label
- Category chips
- Google Map
- User location dot
- Search radius circle
- Event pins
- Bottom event preview card
- Recenter button
- Radius selector: 2 km, 5 km, 10 km, 25 km
- `Search this area` button when user drags map

MVP recommendation:

- Keep search fixed around user location.
- Add `Search this area` later.

---

## 15. Appium Testing Plan

Appium tests should test the real mobile experience, not backend logic directly.

Backend should support testing by providing:

- Staging environment
- Seeded test users
- Seeded test events
- Known event coordinates
- Predictable API responses

Example Appium flow:

```text
1. Open app.
2. Login with test user.
3. Mock user location as Koramangala, Bangalore.
4. App calls backend nearby API.
5. Verify map screen loads.
6. Verify event marker appears.
7. Tap event marker.
8. Verify bottom sheet opens.
9. Tap event card.
10. Verify event details screen opens.
11. Tap directions.
12. Verify external maps intent or URL opens.
```

Suggested staging seed data:

| Event | Latitude | Longitude | Purpose |
|---|---:|---:|---|
| Test Party Near User | 12.9355 | 77.6250 | Should appear within 10 km |
| Test Party Far Away | 13.2000 | 77.9000 | Should not appear within 10 km |
| Expired Event | 12.9360 | 77.6260 | Should not appear |
| Pending Event | 12.9370 | 77.6270 | Should not appear to normal user |

---

## 16. Security Requirements

### 16.1 Authentication

- Use password hashing with bcrypt or argon2.
- Never store raw passwords.
- Use short-lived access tokens.
- Use refresh tokens.
- Add rate limiting to login.
- Add email verification later.

---

### 16.2 Authorization

- Normal users can browse, view, favorite, and report.
- Organizers can submit and edit their own events.
- Admins can approve, reject, publish, unpublish, and delete events.

---

### 16.3 Location Privacy

- Do not store permanent user location in MVP.
- Use location only for search requests.
- Do not store location history.
- Do not expose user location to organizers.
- Use HTTPS only.

---

### 16.4 Media Security

- Validate image file type.
- Limit poster size.
- Use signed upload URLs.
- Store files in object storage.
- Avoid routing large image uploads through the app server.

---

### 16.5 Admin Safety

- Require admin role for moderation APIs.
- Keep audit fields like `approved_by_user_id` and `approved_at`.
- Use soft delete rather than hard delete.

---

## 17. API Error Format

Use a consistent error response.

```json
{
  "error": {
    "code": "EVENT_NOT_FOUND",
    "message": "Event not found",
    "details": null
  }
}
```

Common error codes:

| Code | Meaning |
|---|---|
| `AUTH_REQUIRED` | User is not logged in |
| `INVALID_CREDENTIALS` | Wrong email/password |
| `FORBIDDEN` | User lacks permission |
| `EVENT_NOT_FOUND` | Event does not exist |
| `EVENT_NOT_PUBLISHED` | Event is not visible |
| `INVALID_LOCATION` | Latitude/longitude invalid |
| `INVALID_RADIUS` | Radius too large or invalid |
| `POSTER_REQUIRED` | Event poster missing |
| `VALIDATION_ERROR` | Invalid request body |

---

## 18. Validation Rules

### Event Validation

| Field | Rule |
|---|---|
| name | Required, 3-120 characters |
| description | Required, 20-5000 characters |
| start_at | Required, must be before `end_at` |
| end_at | Required, must be after `start_at` |
| latitude | Required, between -90 and 90 |
| longitude | Required, between -180 and 180 |
| radius_km | Default 10, max 50 for MVP |
| poster_url | Required |
| city | Required |
| venue_name | Required |

### Media Validation

| Field | Rule |
|---|---|
| content_type | Only image/jpeg, image/png, image/webp |
| max_size | Suggested 5 MB for MVP |
| purpose | Must be `event_poster` initially |

---

## 19. Suggested FastAPI Folder Structure

```text
app/
  main.py
  core/
    config.py
    database.py
    security.py
    errors.py
  auth/
    router.py
    schemas.py
    service.py
    dependencies.py
  users/
    router.py
    models.py
    schemas.py
    service.py
  organizers/
    router.py
    models.py
    schemas.py
    service.py
  events/
    router.py
    models.py
    schemas.py
    service.py
    geo.py
  media/
    router.py
    schemas.py
    service.py
  analytics/
    router.py
    models.py
    schemas.py
    service.py
  admin/
    router.py
    schemas.py
    service.py
  common/
    pagination.py
    permissions.py
    utils.py
  tests/
    test_auth.py
    test_events.py
    test_nearby.py
    test_admin.py
alembic/
  versions/
Dockerfile
docker-compose.yml
.env.example
README.md
```

---

## 20. Environment Variables

```env
APP_ENV=local
APP_NAME=event-discovery-api
API_PREFIX=/v1

DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/events_db

JWT_SECRET_KEY=change_me
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=30

STORAGE_PROVIDER=r2
STORAGE_BUCKET=event-posters
STORAGE_PUBLIC_BASE_URL=https://cdn.example.com
STORAGE_ACCESS_KEY_ID=change_me
STORAGE_SECRET_ACCESS_KEY=change_me
STORAGE_ENDPOINT_URL=https://example.r2.cloudflarestorage.com

DEFAULT_RADIUS_KM=10
MAX_RADIUS_KM=50

GOOGLE_MAPS_API_KEY=frontend_only_or_later_backend_key
```

Note: Google Maps key should usually be used on frontend for map rendering. Keep backend Google usage optional for later geocoding/place workflows.

---

## 21. Docker Compose for Local Development

```yaml
version: "3.9"

services:
  api:
    build: .
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      - db

  db:
    image: postgis/postgis:16-3.4
    environment:
      POSTGRES_DB: events_db
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7
    ports:
      - "6379:6379"

volumes:
  postgres_data:
```

---

## 22. MVP Implementation Phases

## Phase 0 — Project Setup

- Create FastAPI project.
- Add PostgreSQL + PostGIS.
- Add Docker Compose.
- Add SQLAlchemy.
- Add Alembic.
- Add config/env handling.
- Add health check API.

Deliverable:

```text
GET /health works
Database connection works
Alembic migrations work
```

---

## Phase 1 — Auth and Users

- Register API.
- Login API.
- JWT access token.
- JWT refresh token.
- Current user API.
- Basic role support.

Deliverable:

```text
User can register, login, and access protected APIs.
```

---

## Phase 2 — Event Submission

- Event model.
- Organizer profile model.
- Submit event API.
- Poster URL support.
- Event status flow.
- Admin approve/reject APIs.

Deliverable:

```text
User can submit event.
Admin can approve event.
Only approved events become public.
```

---

## Phase 3 — Geo Search and Map Markers

- Add PostGIS geo point.
- Add nearby search API.
- Add map markers API.
- Add distance calculation.
- Add radius validation.

Deliverable:

```text
App can send user latitude/longitude and receive nearby event pins.
```

---

## Phase 4 — Event Details and Directions

- Event details API.
- Google Maps direction URL API.
- Event view tracking.
- Direction click tracking.

Deliverable:

```text
User can tap event marker, open details, and open directions.
```

---

## Phase 5 — Favorites and Reports

- Add favorite API.
- Remove favorite API.
- My favorites API.
- Report event API.

Deliverable:

```text
User can save and report events.
```

---

## Phase 6 — Testing and Staging

- Unit tests.
- API tests.
- Seed data.
- Staging environment.
- Appium test support.

Deliverable:

```text
Backend is testable by mobile automation.
```

---

## 23. MVP API Checklist

### Auth

- [ ] `POST /auth/register`
- [ ] `POST /auth/login`
- [ ] `POST /auth/refresh`
- [ ] `POST /auth/logout`

### User

- [ ] `GET /users/me`
- [ ] `PATCH /users/me`

### Organizer

- [ ] `POST /organizer/profile`
- [ ] `GET /organizer/profile/me`

### Events

- [ ] `POST /events`
- [ ] `GET /events/{event_id}`
- [ ] `PATCH /events/{event_id}`
- [ ] `POST /events/{event_id}/cancel`
- [ ] `DELETE /events/{event_id}`

### Nearby / Map

- [ ] `POST /events/nearby`
- [ ] `POST /events/map-markers`
- [ ] `GET /events/{event_id}/directions`

### Media

- [ ] `POST /media/upload-url`

### Favorites

- [ ] `POST /events/{event_id}/favorite`
- [ ] `DELETE /events/{event_id}/favorite`
- [ ] `GET /users/me/favorites`

### Analytics

- [ ] `POST /events/{event_id}/view`
- [ ] `POST /events/{event_id}/interactions`

### Reports

- [ ] `POST /events/{event_id}/report`

### Admin

- [ ] `GET /admin/events?status=pending_review`
- [ ] `POST /admin/events/{event_id}/approve`
- [ ] `POST /admin/events/{event_id}/reject`
- [ ] `POST /admin/events/{event_id}/unpublish`
- [ ] `GET /admin/stats`

---

## 24. Future Features

### Better Maps

- Google Places autocomplete for event creation.
- Reverse geocoding.
- Search this area.
- Clustered markers.
- Travel time and ETA.
- Route preview inside app.

### Notifications

- Push notifications for nearby events.
- Reminder before favorited event starts.
- Organizer event approval notification.

### Monetization

- Featured listings.
- Paid promotions.
- Organizer subscription.
- Ticket booking.
- Sponsored map pins.

### Event Quality

- AI poster moderation.
- Duplicate event detection.
- Fake event reporting.
- Organizer verification.

### Personalization

- User interests.
- Recommended events.
- Category preference.
- City preference.

---

## 25. Key Design Decision Summary

The most important backend decision is this:

```text
Use PostGIS for event search.
Use Google Maps only for frontend display and directions.
```

This keeps the system fast, cheaper, and easier to scale.

The app flow should be:

```text
User location -> Backend nearby search -> Map marker JSON -> Frontend Google Map pins
```

For MVP, build only what is needed to prove the core experience:

```text
Login -> Submit event -> Admin approves -> User sees nearby event pins on map -> User opens details -> User opens directions
```

---

## 26. Recommended First Build Order

1. Create FastAPI project.
2. Add PostgreSQL + PostGIS Docker setup.
3. Build auth APIs.
4. Build event model and submit event API.
5. Build admin approve/reject APIs.
6. Build nearby search API.
7. Build map markers API.
8. Connect Flutter map screen.
9. Add event detail page.
10. Add directions URL.
11. Add analytics tracking.
12. Add favorites and reports.

---

## 27. Final MVP Definition

The MVP is complete when:

- Users can register and log in.
- Users/organizers can submit events with poster and location.
- Admin can approve submitted events using API/Postman.
- Approved events are searchable by radius.
- Flutter app can show Google Map with event pins.
- Tapping a pin shows event preview.
- Tapping event opens details.
- Directions button opens Google Maps.
- Expired events are hidden automatically.
- Views, direction clicks, and favorites are tracked.

