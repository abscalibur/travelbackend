from enum import StrEnum


class UserRole(StrEnum):
    USER = "user"
    ORGANIZER = "organizer"
    ADMIN = "admin"


class EventCategory(StrEnum):
    PARTY = "party"
    CONCERT = "concert"
    FESTIVAL = "festival"
    MEETUP = "meetup"
    WORKSHOP = "workshop"
    OTHER = "other"


class EventStatus(StrEnum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    PUBLISHED = "published"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    REJECTED = "rejected"


class InteractionType(StrEnum):
    VIEW = "view"
    FAVORITE = "favorite"
    UNFAVORITE = "unfavorite"
    DIRECTION_CLICK = "direction_click"
    SHARE = "share"
    REPORT = "report"
    POSTER_CLICK = "poster_click"


class ReportReason(StrEnum):
    FAKE = "fake"
    OFFENSIVE = "offensive"
    WRONG_LOCATION = "wrong_location"
    EXPIRED = "expired"
    SPAM = "spam"
    OTHER = "other"


class ReportStatus(StrEnum):
    OPEN = "open"
    REVIEWED = "reviewed"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class EventViewSource(StrEnum):
    LIST = "list"
    MAP = "map"
    SEARCH = "search"
    SHARE = "share"
