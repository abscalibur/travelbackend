from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.analytics.models import EventInteraction, EventView  # noqa: F401
from app.common.enums import EventCategory, EventStatus, UserRole
from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.events.geo import geography_point
from app.events.models import Event
from app.events.service import generate_unique_slug
from app.organizers.models import OrganizerProfile
from app.users.models import User


async def get_or_create_user(session, email: str, password: str, role: UserRole, full_name: str) -> User:
    user = await session.scalar(select(User).where(User.email == email))
    if user:
        return user
    user = User(email=email, password_hash=hash_password(password), role=role, full_name=full_name, is_verified=True)
    session.add(user)
    await session.flush()
    return user


async def seed() -> None:
    async with AsyncSessionLocal() as session:
        admin = await get_or_create_user(session, "admin@example.com", "AdminPassword123", UserRole.ADMIN, "Admin User")
        user = await get_or_create_user(session, "user@example.com", "UserPassword123", UserRole.USER, "Test User")
        organizer = await get_or_create_user(
            session,
            "organizer@example.com",
            "OrganizerPassword123",
            UserRole.ORGANIZER,
            "Neon Events",
        )

        profile = await session.scalar(select(OrganizerProfile).where(OrganizerProfile.user_id == organizer.id))
        if not profile:
            session.add(
                OrganizerProfile(
                    user_id=organizer.id,
                    display_name="Neon Events",
                    bio="Curated party and nightlife events in Bangalore.",
                    contact_email="events@example.com",
                    instagram_url="https://instagram.com/neonevents",
                )
            )

        now = datetime.now(UTC)
        seed_events = [
            {
                "name": "Test Party Near User",
                "description": "A seeded rooftop party near Koramangala for local map and Appium testing.",
                "short_description": "Seeded party near Koramangala.",
                "status": EventStatus.PUBLISHED,
                "latitude": 12.9355,
                "longitude": 77.6250,
                "start_at": now + timedelta(days=7),
                "end_at": now + timedelta(days=7, hours=5),
            },
            {
                "name": "Test Party Far Away",
                "description": "A seeded party far from Koramangala that should not appear inside a 10 km radius.",
                "short_description": "Seeded party outside the default radius.",
                "status": EventStatus.PUBLISHED,
                "latitude": 13.2000,
                "longitude": 77.9000,
                "start_at": now + timedelta(days=8),
                "end_at": now + timedelta(days=8, hours=5),
            },
            {
                "name": "Expired Event",
                "description": "A seeded expired event that should be hidden automatically from discovery APIs.",
                "short_description": "Seeded expired event.",
                "status": EventStatus.PUBLISHED,
                "latitude": 12.9360,
                "longitude": 77.6260,
                "start_at": now - timedelta(days=3),
                "end_at": now - timedelta(days=2),
            },
            {
                "name": "Pending Event",
                "description": "A seeded pending event that should be hidden until an admin approves it.",
                "short_description": "Seeded pending event.",
                "status": EventStatus.PENDING_REVIEW,
                "latitude": 12.9370,
                "longitude": 77.6270,
                "start_at": now + timedelta(days=9),
                "end_at": now + timedelta(days=9, hours=5),
            },
        ]

        for item in seed_events:
            existing = await session.scalar(select(Event).where(Event.name == item["name"]))
            if existing:
                continue
            approved_by_user_id = admin.id if item["status"] == EventStatus.PUBLISHED else None
            approved_at = now if item["status"] == EventStatus.PUBLISHED else None
            published_at = now if item["status"] == EventStatus.PUBLISHED else None
            event = Event(
                name=item["name"],
                slug=await generate_unique_slug(session, item["name"]),
                description=item["description"],
                short_description=item["short_description"],
                category=EventCategory.PARTY,
                status=item["status"],
                start_at=item["start_at"],
                end_at=item["end_at"],
                timezone="Asia/Kolkata",
                poster_url=f"http://localhost:8000/static/posters/{item['name'].lower().replace(' ', '-')}.jpg",
                thumbnail_url=f"http://localhost:8000/static/posters/{item['name'].lower().replace(' ', '-')}-thumb.jpg",
                organizer_id=organizer.id,
                venue_name="Skyline Rooftop",
                address_line="100 Feet Road, Indiranagar",
                city="Bangalore",
                state="Karnataka",
                country="India",
                postal_code="560038",
                latitude=item["latitude"],
                longitude=item["longitude"],
                geo_point=geography_point(item["latitude"], item["longitude"]),
                entry_fee=999,
                currency="INR",
                min_age=21,
                tags=["DJ", "rooftop", "nightlife"],
                created_by_user_id=organizer.id,
                approved_by_user_id=approved_by_user_id,
                approved_at=approved_at,
                published_at=published_at,
            )
            session.add(event)

        await session.commit()
        print("Seed complete.")
        print("Admin:     admin@example.com / AdminPassword123")
        print("User:      user@example.com / UserPassword123")
        print("Organizer: organizer@example.com / OrganizerPassword123")


if __name__ == "__main__":
    import asyncio

    asyncio.run(seed())
