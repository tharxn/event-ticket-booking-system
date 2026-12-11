from __future__ import annotations

import os
from collections.abc import Generator
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from .models import Base, Booking, Event, User
from .schemas import (
    EventInput,
    EventPatch,
    GoogleLoginInput,
    LoginInput,
    RegisterInput,
    SeatsInput,
    TicketInput,
)
from .security import (
    as_utc,
    decode_token,
    encode_token,
    hash_password,
    utc_now,
    verify_google_credential,
    verify_password,
)


def normalize_database_url(database_url: str) -> str:
    if database_url.startswith("postgres://"):
        return "postgresql+psycopg://" + database_url[len("postgres://") :]
    if database_url.startswith("postgresql://"):
        return "postgresql+psycopg://" + database_url[len("postgresql://") :]
    return database_url


def create_app(
    database_url: str | None = None,
    admin_emails: set[str] | None = None,
    jwt_secret: str | None = None,
    google_client_id: str | None = None,
) -> FastAPI:

    db_url = normalize_database_url(
        database_url
        or os.getenv("DATABASE_URL", "postgresql+psycopg://tickets:tickets@localhost:5432/tickets")
    )

    secret = jwt_secret or os.getenv("JWT_SECRET", "")

    if len(secret) < 32:
        raise RuntimeError("JWT_SECRET must contain at least 32 characters")

    admins = {
        e.lower()
        for e in (
            admin_emails
            if admin_emails is not None
            else set(filter(None, os.getenv("ADMIN_EMAILS", "").split(",")))
        )
    }

    connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}

    engine = create_engine(db_url, connect_args=connect_args, pool_pre_ping=True)

    SessionLocal = sessionmaker(engine, expire_on_commit=False)
    google_client = (
        google_client_id
        if google_client_id is not None
        else os.getenv("GOOGLE_CLIENT_ID", "").strip()
    )

    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        Base.metadata.create_all(engine)
        yield
        engine.dispose()

    app = FastAPI(
        title="Event Ticket Booking API",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url=None,
        lifespan=lifespan,
    )
    app.state.engine = engine
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
        allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type"],
    )

    def db_session() -> Generator[Session, None, None]:

        with SessionLocal() as session:
            yield session

    bearer = HTTPBearer(auto_error=False)

    def current_user(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
        session: Session = Depends(db_session),
    ) -> User:

        if credentials is None:
            raise HTTPException(401, "Authentication required")

        payload = decode_token(credentials.credentials, secret)

        user = session.get(User, payload.get("sub"))

        if user is None:
            raise HTTPException(401, "Account not found")

        synchronize_user_role(user, session)

        return user

    def synchronize_user_role(user: User, session: Session) -> None:
        configured_role = "admin" if user.email.lower() in admins else "user"
        if user.role != configured_role:
            user.role = configured_role
            session.commit()

    def admin_user(user: User = Depends(current_user)) -> User:

        if user.role != "admin":
            raise HTTPException(403, "Administrator access required")

        return user

    def event_dict(event: Event) -> dict[str, Any]:

        return {
            "id": event.id,
            "code": event.code,
            "name": event.name,
            "venue": event.venue,
            "category": event.category,
            "starts_at": as_utc(event.starts_at),
            "ticket_price": event.ticket_price,
            "seats_available": event.seats_available,
        }

    def booking_dict(booking: Booking) -> dict[str, Any]:

        return {
            "id": booking.id,
            "event_id": booking.event_id,
            "event_name": booking.event.name,
            "venue": booking.event.venue,
            "starts_at": as_utc(booking.event.starts_at),
            "tickets": booking.tickets,
            "total_price": booking.total_price,
            "booked_at": booking.booked_at,
            "status": booking.status,
        }

    @app.get("/api/health")
    def health(session: Session = Depends(db_session)) -> dict[str, str]:

        session.execute(select(1))

        return {"status": "ok", "database": "connected"}

    @app.post("/api/auth/register", status_code=201)
    def register(data: RegisterInput, session: Session = Depends(db_session)) -> dict[str, Any]:

        email = data.email.lower()

        user = User(
            email=email,
            name=data.name,
            password_hash=hash_password(data.password),
            role="admin" if email in admins else "user",
        )

        session.add(user)

        try:
            session.commit()

        except IntegrityError as exc:
            session.rollback()

            raise HTTPException(409, "An account with this email already exists") from exc

        return {
            "access_token": encode_token(user, secret),
            "token_type": "bearer",
            "user": {"id": user.id, "email": user.email, "name": user.name, "role": user.role},
        }

    @app.post("/api/auth/login")
    def login(data: LoginInput, session: Session = Depends(db_session)) -> dict[str, Any]:

        user = session.scalar(select(User).where(User.email == data.email.lower()))

        if user is None or not verify_password(data.password, user.password_hash):
            raise HTTPException(401, "Email or password is incorrect")

        synchronize_user_role(user, session)

        return {
            "access_token": encode_token(user, secret),
            "token_type": "bearer",
            "user": {"id": user.id, "email": user.email, "name": user.name, "role": user.role},
        }

    @app.post("/api/auth/google")
    def google_login(
        data: GoogleLoginInput, session: Session = Depends(db_session)
    ) -> dict[str, Any]:
        if not google_client:
            raise HTTPException(503, "Google sign-in is not configured on this server")

        claims = verify_google_credential(data.credential, google_client)
        email = str(claims.get("email", "")).strip().lower()
        google_sub = str(claims.get("sub", ""))
        if not email or not google_sub or claims.get("email_verified") is not True:
            raise HTTPException(401, "Google account must have a verified email address")

        user = session.scalar(select(User).where(User.google_sub == google_sub))
        if user is None:
            user = session.scalar(select(User).where(User.email == email))
            if user is not None and user.google_sub not in (None, google_sub):
                raise HTTPException(409, "This account is linked to a different Google account")
            if user is None:
                import secrets

                name = str(claims.get("name") or email.partition("@")[0]).strip()[:120]
                user = User(
                    email=email,
                    name=name or email.partition("@")[0],
                    password_hash=hash_password(secrets.token_urlsafe(48)),
                    google_sub=google_sub,
                    role="admin" if email in admins else "user",
                )
                session.add(user)
            else:
                user.google_sub = google_sub

        synchronize_user_role(user, session)

        try:
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(
                409, "This Google account is already linked to another user"
            ) from exc

        return {
            "access_token": encode_token(user, secret),
            "token_type": "bearer",
            "user": {"id": user.id, "email": user.email, "name": user.name, "role": user.role},
        }

    @app.get("/api/auth/me")
    def me(user: User = Depends(current_user)) -> dict[str, str]:

        return {"id": user.id, "email": user.email, "name": user.name, "role": user.role}

    def event_query(
        session: Session,
        *,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        upcoming: bool = True,
    ) -> list[Event]:

        query = select(Event)

        if upcoming:
            query = query.where(Event.starts_at > utc_now())

        if name:
            query = query.where(Event.name.ilike(f"%{name.strip()}%"))

        if venue:
            query = query.where(Event.venue.ilike(f"%{venue.strip()}%"))

        if category:
            query = query.where(Event.category.ilike(f"%{category.strip()}%"))

        if date_from:
            query = query.where(Event.starts_at >= date_from)

        if date_to:
            query = query.where(Event.starts_at <= date_to)

        if min_price is not None:
            query = query.where(Event.ticket_price >= min_price)

        if max_price is not None:
            query = query.where(Event.ticket_price <= max_price)

        return list(session.scalars(query.order_by(Event.starts_at).limit(100)))

    @app.get("/api/admin/events")
    def admin_events(
        _: User = Depends(admin_user), session: Session = Depends(db_session)
    ) -> dict[str, Any]:
        rows = list(session.scalars(select(Event).order_by(Event.starts_at).limit(500)))
        return {"items": [event_dict(event) for event in rows], "total": len(rows)}

    @app.get("/api/events")
    def list_events(session: Session = Depends(db_session)) -> dict[str, Any]:

        rows = event_query(session)

        return {"items": [event_dict(x) for x in rows], "total": len(rows)}

    @app.get("/api/events/search")
    def search_events(
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        min_price: Decimal | None = Query(default=None, ge=0),
        max_price: Decimal | None = Query(default=None, ge=0),
        session: Session = Depends(db_session),
    ) -> dict[str, Any]:

        if min_price is not None and max_price is not None and min_price > max_price:
            raise HTTPException(422, "Minimum price cannot exceed maximum price")

        rows = event_query(
            session,
            name=name,
            venue=venue,
            category=category,
            date_from=date_from,
            date_to=date_to,
            min_price=min_price,
            max_price=max_price,
        )

        return {"items": [event_dict(x) for x in rows], "total": len(rows)}

    @app.get("/api/events/{event_id}")
    def get_event(event_id: str, session: Session = Depends(db_session)) -> dict[str, Any]:

        event = session.get(Event, event_id)

        if event is None:
            raise HTTPException(404, "Event not found")

        return event_dict(event)

    @app.post("/api/events", status_code=201)
    def create_event(
        data: EventInput, _: User = Depends(admin_user), session: Session = Depends(db_session)
    ) -> dict[str, Any]:

        event = Event(**data.model_dump())

        session.add(event)

        try:
            session.commit()

        except IntegrityError as exc:
            session.rollback()

            raise HTTPException(409, "An event with this code already exists") from exc

        session.refresh(event)

        return event_dict(event)

    @app.put("/api/events/{event_id}")
    def update_event(
        event_id: str,
        data: EventPatch,
        _: User = Depends(admin_user),
        session: Session = Depends(db_session),
    ) -> dict[str, Any]:

        event = session.get(Event, event_id)

        if event is None:
            raise HTTPException(404, "Event not found")

        changes = data.model_dump(exclude_unset=True)
        if "seats_available" in changes and changes["seats_available"] is not None:
            reserved = session.scalar(
                select(func.coalesce(func.sum(Booking.tickets), 0)).where(
                    Booking.event_id == event_id, Booking.status == "confirmed"
                )
            )
            if changes["seats_available"] < reserved:
                raise HTTPException(409, "Available seats cannot be set below confirmed tickets")

        if (
            "starts_at" in changes
            and changes["starts_at"] is not None
            and changes["starts_at"].tzinfo is None
        ):
            changes["starts_at"] = changes["starts_at"].replace(tzinfo=UTC)

        if "code" in changes and changes["code"]:
            changes["code"] = changes["code"].upper()

        for key, value in changes.items():
            if value is not None:
                setattr(event, key, value)

        try:
            session.commit()

        except IntegrityError as exc:
            session.rollback()

            raise HTTPException(409, "An event with this code already exists") from exc

        session.refresh(event)

        return event_dict(event)

    @app.delete("/api/events/{event_id}", status_code=204)
    def delete_event(
        event_id: str, _: User = Depends(admin_user), session: Session = Depends(db_session)
    ) -> None:

        event = session.get(Event, event_id)

        if event is None:
            raise HTTPException(404, "Event not found")

        if session.scalar(
            select(func.count()).select_from(Booking).where(Booking.event_id == event_id)
        ):
            raise HTTPException(409, "Events with booking history cannot be deleted")

        session.delete(event)

        session.commit()

    @app.post("/api/events/{event_id}/add-seats")
    def add_seats(
        event_id: str,
        data: SeatsInput,
        _: User = Depends(admin_user),
        session: Session = Depends(db_session),
    ) -> dict[str, Any]:

        event = session.get(Event, event_id)

        if event is None:
            raise HTTPException(404, "Event not found")

        event.seats_available += data.seats

        session.commit()

        session.refresh(event)

        return event_dict(event)

    @app.post("/api/events/{event_id}/book", status_code=201)
    def book_event(
        event_id: str,
        data: TicketInput,
        user: User = Depends(current_user),
        session: Session = Depends(db_session),
    ) -> dict[str, Any]:

        now = utc_now()

        reservation = session.execute(
            update(Event)
            .where(
                Event.id == event_id, Event.starts_at > now, Event.seats_available >= data.tickets
            )
            .values(seats_available=Event.seats_available - data.tickets)
        )

        if reservation.rowcount != 1:
            event = session.get(Event, event_id)

            session.rollback()

            if event is None:
                raise HTTPException(404, "Event not found")

            if as_utc(event.starts_at) <= now:
                raise HTTPException(409, "This event has already started")

            raise HTTPException(409, "Not enough seats are available")

        event = session.get(Event, event_id)

        booking = Booking(
            user_id=user.id,
            event_id=event_id,
            tickets=data.tickets,
            total_price=event.ticket_price * data.tickets,
            booked_at=now,
            status="confirmed",
        )

        session.add(booking)

        session.commit()

        session.refresh(booking)

        return booking_dict(booking)

    @app.get("/api/bookings/me")
    def my_bookings(
        user: User = Depends(current_user), session: Session = Depends(db_session)
    ) -> dict[str, Any]:

        rows = list(
            session.scalars(
                select(Booking).where(Booking.user_id == user.id).order_by(Booking.booked_at.desc())
            )
        )

        return {"items": [booking_dict(x) for x in rows], "total": len(rows)}

    @app.post("/api/bookings/{booking_id}/cancel")
    def cancel_booking(
        booking_id: str, user: User = Depends(current_user), session: Session = Depends(db_session)
    ) -> dict[str, Any]:

        booking = session.get(Booking, booking_id)

        if booking is None:
            raise HTTPException(404, "Booking not found")

        if booking.user_id != user.id:
            raise HTTPException(403, "You can only cancel your own bookings")

        if booking.status == "cancelled":
            raise HTTPException(409, "This booking has already been cancelled")

        if as_utc(booking.event.starts_at) <= utc_now():
            raise HTTPException(409, "Bookings can only be cancelled before the event starts")

        changed = session.execute(
            update(Booking)
            .where(
                Booking.id == booking_id,
                Booking.user_id == user.id,
                Booking.status == "confirmed",
            )
            .values(status="cancelled")
        )
        if changed.rowcount != 1:
            session.rollback()
            raise HTTPException(409, "This booking has already been cancelled")

        session.execute(
            update(Event)
            .where(Event.id == booking.event_id)
            .values(seats_available=Event.seats_available + booking.tickets)
        )
        session.commit()

        session.refresh(booking)

        return booking_dict(booking)

    frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if frontend_dist.is_dir():
        app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")

    return app


app = create_app()
