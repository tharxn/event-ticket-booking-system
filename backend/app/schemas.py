from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

EmailAddress = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=3,
        max_length=320,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    ),
]


class RegisterInput(BaseModel):
    email: EmailAddress
    password: Annotated[str, StringConstraints(min_length=10, max_length=128)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class LoginInput(BaseModel):
    email: EmailAddress
    password: str


class GoogleLoginInput(BaseModel):
    credential: Annotated[str, StringConstraints(min_length=20, max_length=8192)]


class EventInput(BaseModel):
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=40)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=180)]
    venue: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=180)]
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=40)]
    starts_at: datetime
    ticket_price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    seats_available: int = Field(ge=0, le=1_000_000)

    @field_validator("starts_at")
    @classmethod
    def normalize_datetime(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.upper()


class EventPatch(BaseModel):
    code: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=40)] | None
    ) = None
    name: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=180)]
        | None
    ) = None
    venue: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=180)]
        | None
    ) = None
    category: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=40)] | None
    ) = None
    starts_at: datetime | None = None
    ticket_price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    seats_available: int | None = Field(default=None, ge=0, le=1_000_000)


class TicketInput(BaseModel):
    tickets: int = Field(ge=1, le=20)


class SeatsInput(BaseModel):
    seats: int = Field(ge=1, le=1_000_000)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime
    ticket_price: Decimal
    seats_available: int


class BookingOut(BaseModel):
    id: str
    event_id: str
    event_name: str
    venue: str
    starts_at: datetime
    tickets: int
    total_price: Decimal
    booked_at: datetime
    status: str
