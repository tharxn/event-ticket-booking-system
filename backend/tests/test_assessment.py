import os

import pytest
from fastapi.testclient import TestClient

from app.main import create_app, normalize_database_url


def make_client(tmp_path, google_client_id=None):
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'assessment.db'}",
        admin_emails={"admin@example.com"},
        jwt_secret="test-secret-that-is-long-enough-for-tests",
        google_client_id=google_client_id,
    )
    return TestClient(app)


def register(client, email="guest@example.com", password="correct-horse-battery"):
    response = client.post(
        "/api/auth/register", json={"email": email, "password": password, "name": "Guest"}
    )
    assert response.status_code == 201
    return response.json()["access_token"]


def test_registration_login_and_admin_role(tmp_path):
    with make_client(tmp_path) as client:
        user_token = register(client)
        admin_token = register(client, "admin@example.com")
        assert (
            client.get("/api/auth/me", headers={"Authorization": f"Bearer {user_token}"}).json()[
                "role"
            ]
            == "user"
        )
        assert (
            client.get("/api/auth/me", headers={"Authorization": f"Bearer {admin_token}"}).json()[
                "role"
            ]
            == "admin"
        )
        assert (
            client.post(
                "/api/auth/login",
                json={"email": "guest@example.com", "password": "correct-horse-battery"},
            ).status_code
            == 200
        )
        assert (
            client.post(
                "/api/auth/login", json={"email": "guest@example.com", "password": "wrong-password"}
            ).status_code
            == 401
        )


def test_event_admin_access_search_and_unique_code(tmp_path):
    with make_client(tmp_path) as client:
        user = register(client)
        admin = register(client, "admin@example.com")
        user_headers = {"Authorization": f"Bearer {user}"}
        admin_headers = {"Authorization": f"Bearer {admin}"}
        event = {
            "code": "JAZZ-2027",
            "name": "Jazz Under the Stars",
            "venue": "Riverside Hall",
            "category": "concert",
            "starts_at": "2027-07-18T19:00:00Z",
            "ticket_price": "45.00",
            "seats_available": 120,
        }
        assert client.post("/api/events", json=event, headers=user_headers).status_code == 403
        assert client.get("/api/admin/events", headers=user_headers).status_code == 403
        created = client.post("/api/events", json=event, headers=admin_headers)
        assert created.status_code == 201
        assert client.post("/api/events", json=event, headers=admin_headers).status_code == 409
        assert (
            client.get("/api/events/search?venue=Riverside&category=concert").json()["items"][0][
                "id"
            ]
            == created.json()["id"]
        )
        assert (
            client.put(
                f"/api/events/{created.json()['id']}",
                json={"ticket_price": "50.00"},
                headers=admin_headers,
            ).status_code
            == 200
        )
        assert (
            client.delete(f"/api/events/{created.json()['id']}", headers=admin_headers).status_code
            == 204
        )


def test_booking_atomic_rules_cancel_and_restore_inventory(tmp_path):
    with make_client(tmp_path) as client:
        admin = register(client, "admin@example.com")
        user = register(client)
        headers = {"Authorization": f"Bearer {user}"}
        event = {
            "code": "PLAY-2027",
            "name": "The Winter Play",
            "venue": "Main Theatre",
            "category": "theatre",
            "starts_at": "2027-11-22T19:00:00Z",
            "ticket_price": "32.50",
            "seats_available": 4,
        }
        created = client.post(
            "/api/events", json=event, headers={"Authorization": f"Bearer {admin}"}
        ).json()
        path = f"/api/events/{created['id']}/book"
        assert client.post(path, json={"tickets": 0}, headers=headers).status_code == 422
        assert client.post(path, json={"tickets": 1.5}, headers=headers).status_code == 422
        assert client.post(path, json={"tickets": 5}, headers=headers).status_code == 409
        assert client.get(f"/api/events/{created['id']}").json()["seats_available"] == 4
        booking = client.post(path, json={"tickets": 2}, headers=headers)
        assert booking.status_code == 201
        assert booking.json()["total_price"] == "65.00"
        event_path = f"/api/events/{created['id']}"
        admin_headers = {"Authorization": f"Bearer {admin}"}
        assert (
            client.put(event_path, json={"seats_available": 1}, headers=admin_headers).status_code
            == 409
        )
        assert (
            client.put(
                event_path, json={"ticket_price": "99.00"}, headers=admin_headers
            ).status_code
            == 200
        )
        stored_booking = client.get("/api/bookings/me", headers=headers).json()["items"][0]
        assert stored_booking["status"] == "confirmed"
        assert stored_booking["total_price"] == "65.00"
        assert (
            client.post(f"/api/bookings/{booking.json()['id']}/cancel", headers=headers).status_code
            == 200
        )
        assert client.get(f"/api/events/{created['id']}").json()["seats_available"] == 4
        assert (
            client.post(f"/api/bookings/{booking.json()['id']}/cancel", headers=headers).status_code
            == 409
        )


def test_only_owner_can_cancel_and_past_events_cannot_be_booked(tmp_path):
    with make_client(tmp_path) as client:
        admin = register(client, "admin@example.com")
        owner, other = register(client), register(client, "other@example.com")
        ah = {"Authorization": f"Bearer {admin}"}
        oh = {"Authorization": f"Bearer {owner}"}
        xh = {"Authorization": f"Bearer {other}"}
        event = {
            "code": "OLD-2020",
            "name": "Past Show",
            "venue": "Hall",
            "category": "concert",
            "starts_at": "2020-01-01T00:00:00Z",
            "ticket_price": "10.00",
            "seats_available": 10,
        }
        past = client.post("/api/events", json=event, headers=ah).json()
        assert (
            client.post(
                f"/api/events/{past['id']}/book", json={"tickets": 1}, headers=oh
            ).status_code
            == 409
        )
        upcoming = {**event, "code": "UPCOMING", "starts_at": "2027-12-30T00:00:00Z"}
        upcoming_event = client.post("/api/events", json=upcoming, headers=ah).json()
        booking = client.post(
            f"/api/events/{upcoming_event['id']}/book", json={"tickets": 1}, headers=oh
        ).json()
        assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=xh).status_code == 403


def test_admin_can_add_seats_and_public_list_only_returns_upcoming(tmp_path):
    with make_client(tmp_path) as client:
        admin = register(client, "admin@example.com")
        ah = {"Authorization": f"Bearer {admin}"}
        event = {
            "code": "FUTURE",
            "name": "Future Conference",
            "venue": "Expo Center",
            "category": "conference",
            "starts_at": "2027-09-08T09:00:00Z",
            "ticket_price": "100.00",
            "seats_available": 20,
        }
        created = client.post("/api/events", json=event, headers=ah).json()
        assert (
            client.post(
                f"/api/events/{created['id']}/add-seats", json={"seats": 30}, headers=ah
            ).json()["seats_available"]
            == 50
        )
        assert (
            client.post(
                f"/api/events/{created['id']}/add-seats", json={"seats": 0}, headers=ah
            ).status_code
            == 422
        )
        assert all(x["starts_at"] > "2026-12-10" for x in client.get("/api/events").json()["items"])


def test_search_supports_name_category_dates_and_price_range(tmp_path):
    with make_client(tmp_path) as client:
        admin = register(client, "admin@example.com")
        headers = {"Authorization": f"Bearer {admin}"}
        first = {
            "code": "VALUE-27",
            "name": "Value Design Summit",
            "venue": "North Hall",
            "category": "conference",
            "starts_at": "2027-05-10T09:00:00Z",
            "ticket_price": "45.00",
            "seats_available": 12,
        }
        second = {
            **first,
            "code": "GALA-27",
            "name": "Autumn Gala",
            "category": "theatre",
            "starts_at": "2027-10-20T20:00:00Z",
            "ticket_price": "120.00",
        }
        one = client.post("/api/events", json=first, headers=headers)
        two = client.post("/api/events", json=second, headers=headers)
        assert one.status_code == two.status_code == 201
        result = client.get(
            "/api/events/search?name=Design&category=conference&date_from=2027-05-01T00:00:00Z&date_to=2027-06-01T00:00:00Z&min_price=40&max_price=50"
        )
        assert [item["code"] for item in result.json()["items"]] == ["VALUE-27"]


def test_duplicate_event_code_update_and_started_event_cancellation(tmp_path):
    with make_client(tmp_path) as client:
        admin = register(client, "admin@example.com")
        user = register(client)
        ah = {"Authorization": f"Bearer {admin}"}
        uh = {"Authorization": f"Bearer {user}"}
        base = {
            "name": "Live Show",
            "venue": "Grand Hall",
            "category": "concert",
            "starts_at": "2027-08-16T19:30:00Z",
            "ticket_price": "28.00",
            "seats_available": 5,
        }
        first = client.post("/api/events", json={**base, "code": "LIVE-1"}, headers=ah).json()
        second = client.post("/api/events", json={**base, "code": "LIVE-2"}, headers=ah).json()
        assert (
            client.put(
                f"/api/events/{second['id']}", json={"code": first["code"]}, headers=ah
            ).status_code
            == 409
        )
        booking = client.post(
            f"/api/events/{second['id']}/book", json={"tickets": 1}, headers=uh
        ).json()
        assert (
            client.put(
                f"/api/events/{second['id']}",
                json={"starts_at": "2020-01-01T00:00:00Z"},
                headers=ah,
            ).status_code
            == 200
        )
        assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=uh).status_code == 409
        assert client.get(f"/api/events/{second['id']}").json()["seats_available"] == 4
        assert (
            client.get("/api/bookings/me", headers=uh).json()["items"][0]["status"] == "confirmed"
        )


@pytest.mark.skipif(not os.getenv("RUN_POSTGRES_SMOKE"), reason="CI PostgreSQL service smoke test")
def test_postgresql_service_health():
    app = create_app(
        database_url=os.environ["DATABASE_URL"],
        admin_emails={"admin@example.com"},
        jwt_secret="test-secret-that-is-long-enough-for-tests",
    )
    with TestClient(app) as client:
        assert client.get("/api/health").json() == {"status": "ok", "database": "connected"}


def test_google_signin_requires_server_client_id(tmp_path, monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
    with make_client(tmp_path) as client:
        response = client.post(
            "/api/auth/google", json={"credential": "a-long-enough-test-credential"}
        )
        assert response.status_code == 503
        assert "not configured" in response.json()["detail"]


def test_google_signin_creates_and_reuses_verified_account(tmp_path, monkeypatch):
    claims = {
        "sub": "google-subject-12345",
        "email": "gather-admin@example.com",
        "email_verified": True,
        "name": "Google Guest",
    }
    monkeypatch.setattr("app.main.verify_google_credential", lambda credential, client_id: claims)
    app = create_app(
        database_url=f"sqlite:///{tmp_path / 'google.db'}",
        admin_emails={"gather-admin@example.com"},
        jwt_secret="test-secret-that-is-long-enough-for-tests",
        google_client_id="test-web-client-id",
    )
    with TestClient(app) as client:
        first = client.post(
            "/api/auth/google", json={"credential": "a-long-enough-test-credential"}
        )
        assert first.status_code == 200
        assert first.json()["user"]["role"] == "admin"
        profile = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {first.json()['access_token']}"},
        )
        assert profile.json()["email"] == claims["email"]
        second = client.post(
            "/api/auth/google", json={"credential": "a-long-enough-test-credential"}
        )
        assert second.status_code == 200
        assert second.json()["user"]["id"] == first.json()["user"]["id"]


def test_configured_admin_email_promotes_existing_account(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'existing-account.db'}"
    secret = "test-secret-that-is-long-enough-for-tests"
    regular_app = create_app(
        database_url=database_url,
        admin_emails=set(),
        jwt_secret=secret,
    )
    with TestClient(regular_app) as regular_client:
        user_token = register(regular_client, "new-admin@example.com")
        assert (
            regular_client.get(
                "/api/auth/me", headers={"Authorization": f"Bearer {user_token}"}
            ).json()["role"]
            == "user"
        )

    admin_app = create_app(
        database_url=database_url,
        admin_emails={"new-admin@example.com"},
        jwt_secret=secret,
    )
    with TestClient(admin_app) as admin_client:
        login = admin_client.post(
            "/api/auth/login",
            json={"email": "new-admin@example.com", "password": "correct-horse-battery"},
        )
        assert login.status_code == 200
        assert login.json()["user"]["role"] == "admin"
        headers = {"Authorization": f"Bearer {user_token}"}
        assert admin_client.get("/api/admin/events", headers=headers).status_code == 200


@pytest.mark.parametrize(
    "url",
    [
        "postgres://user:password@db.example/tickets?sslmode=require",
        "postgresql://user:password@db.example/tickets?sslmode=require",
        "postgresql+psycopg://user:password@db.example/tickets?sslmode=require",
    ],
)
def test_database_provider_urls_normalize_to_psycopg(url):
    assert normalize_database_url(url).startswith("postgresql+psycopg://")
