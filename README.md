# Gather — Event Ticket Booking System

A full-stack event discovery and ticket-booking SPA built for the Incubyte assessment. The project uses React, Tailwind CSS, FastAPI, SQLAlchemy, and PostgreSQL. It is a fresh repository created for this kata.

The requirement-by-requirement completion status and remaining external items are tracked in [ASSESSMENT_CHECKLIST.md](ASSESSMENT_CHECKLIST.md).

Live application: [https://gatther.vercel.app/](https://gatther.vercel.app/)

## What it includes

- Email/password registration and login with signed, expiring JWT access tokens; passwords are stored as salted PBKDF2 hashes.
- Google OpenID Connect sign-in using a verified Google ID token, verified-email account linking, and the same role/JWT rules as password login.
- Admin role assigned only to addresses configured in `ADMIN_EMAILS`.
- Admin event creation, editing, deletion (blocked when booking history exists), and seat increases.
- Public upcoming-event listing and filtering by name, venue, category, date range, and price range.
- Seat-safe ticket booking with transactionally checked inventory, booking-time price snapshots, booking history, and owner-only cancellation before the event starts.
- Responsive React single-page app with login/register, discovery, booking, and booking history.
- Docker Compose for PostgreSQL, API, and Nginx-served frontend; GitHub Actions runs the backend suite against PostgreSQL and builds the frontend.

## Project layout

```text
backend/
  app/                 FastAPI app, persistence models, validation schemas, security
  tests/               API acceptance tests
  Dockerfile
  requirements.txt
frontend/
  src/                 React SPA and responsive styles
  Dockerfile           Vite build + Nginx runtime
  nginx.conf
.github/workflows/     backend test and frontend build CI
prompts/               assessment conversation record
screenshots/           final application screenshots
scripts/test.ps1       local acceptance-test runner
```

## Run the full stack with Docker

Requirements: Docker Desktop with its Linux engine running.

1. Copy `.env.example` to `.env` and replace `JWT_SECRET` with a unique secret of at least 32 characters. Set `ADMIN_EMAILS` to the email address that should receive administrator access on registration. To enable Google sign-in, set `GOOGLE_CLIENT_ID` and `VITE_GOOGLE_CLIENT_ID` to the same Google OAuth web client ID.
2. From the project root, run:

   ```powershell
   docker compose up --build
   ```

3. Open the app at [http://localhost:5173](http://localhost:5173). The API docs are at [http://localhost:8000/api/docs](http://localhost:8000/api/docs), and the database health endpoint is [http://localhost:8000/api/health](http://localhost:8000/api/health).
4. Register with the email set in `ADMIN_EMAILS` to access event management. Register another account to try the customer booking flow.

The schema is versioned with Alembic; the API container applies pending migrations before it starts. The PostgreSQL data is kept in the `ticket_data` Docker volume. Stop the services with `docker compose down`; use `docker compose down -v` only when you intend to delete the database volume.

## Run locally without Docker

Use PostgreSQL 17 or newer and Python 3.11+ / Node 22+.

1. Create a PostgreSQL database and set environment variables in the backend shell:

   ```powershell
   $env:DATABASE_URL = 'postgresql+psycopg://tickets:your-password@localhost:5432/tickets'
   $env:JWT_SECRET = 'replace-with-a-unique-secret-at-least-32-characters'
   $env:ADMIN_EMAILS = 'admin@example.com'
   ```

2. Install and start the API:

   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   alembic upgrade head
   uvicorn app.main:app --reload
   ```

3. In a second terminal, install and start the SPA:

   ```powershell
   cd frontend
   npm ci
   npm run dev
   ```

Open [http://localhost:5173](http://localhost:5173). Vite proxies `/api` requests to the API on port 8000. For Google sign-in in local dev, set `GOOGLE_CLIENT_ID` in the API shell and put `VITE_GOOGLE_CLIENT_ID=<your-web-client-id>` in `frontend/.env.local`, then restart Vite.

## Google sign-in setup

Create an OAuth 2.0 **Web application** client in Google Cloud Console. Add the exact origins where the SPA will run under **Authorized JavaScript origins** (for local development, `http://localhost:5173`; add the deployed origin for production). This implementation uses Google Identity Services to return an ID token to the SPA and verifies its signature, audience, issuer, expiry, and verified email on the API. It does not need a client secret or redirect URI.

Set that client ID as both `GOOGLE_CLIENT_ID` (API) and `VITE_GOOGLE_CLIENT_ID` (frontend build). New Google accounts are created on first sign-in; an existing account with a matching verified email is linked. Admin role comes only from `ADMIN_EMAILS`. The role is synchronized at login and on authenticated requests, so changes to the allowlist take effect for existing accounts.

## API outline

| Area | Endpoint | Access |
| --- | --- | --- |
| Auth | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` | Register/login public; profile authenticated |
| Events | `GET /api/events`, `GET /api/events/search` | Public discovery |
| Events | `GET /api/admin/events` | Admin JWT; all events for management |
| Events | `POST /api/events`, `PUT /api/events/{id}`, `DELETE /api/events/{id}`, `POST /api/events/{id}/add-seats` | Admin JWT |
| Booking | `POST /api/events/{id}/book`, `GET /api/bookings/me` | Authenticated JWT |
| Booking | `POST /api/bookings/{id}/cancel` | Booking owner, before event start |
| Health | `GET /api/health` | Public |

Interactive OpenAPI documentation is available at `/api/docs`.

## Tests and CI

The API acceptance suite covers registration/login and role assignment, event admin permissions, duplicate event codes, filtering, invalid ticket counts, insufficient inventory, booking price snapshots, cancellation ownership and status, past-event rejection, and inventory restoration.

Run locally after installing the backend development dependencies:

```powershell
pip install -r backend/requirements-dev.txt
./scripts/test.ps1
```

The checked-in [test report](test-report.md) records the latest local acceptance run and production frontend build. GitHub Actions applies the Alembic migration, runs the acceptance tests plus a PostgreSQL health smoke test against a PostgreSQL service container, and builds the frontend on pushes and pull requests. The current local run uses SQLite for fast acceptance coverage; the PostgreSQL service job is verified in CI.

## Screenshots

![Event discovery](screenshots/event-discovery.png)

![Search filters and calendar](screenshots/event-filters-calendar.png)

![Responsive event discovery](screenshots/event-discovery-mobile.png)

![Google sign-in setup](screenshots/sign-in-google-setup.png)

![Event management](screenshots/admin-event-management.png)

![My bookings](screenshots/my-bookings.png)

## My AI Usage

I used OpenAI Codex to help translate the assessment into acceptance tests, implement the FastAPI and React application, review business-rule edge cases, and prepare the CI and setup documentation. I chose FastAPI and PostgreSQL, reviewed the generated code, and ran the acceptance tests and frontend build. The initial suite runs exposed missing local dependencies and application edge cases; I addressed those and reran the checks. AI sped up implementation and helped surface race conditions and validation gaps, while tests and code review remained necessary to verify behavior. The chronological visible user/assistant conversation is in `prompts/codex-session.md`; credentials, personal details, and local paths are redacted as permitted by the assessment.

## Submission

Submit the public repository's [`codex/submission-ready` branch](https://github.com/tharxn/event-ticket-booking-system/tree/codex/submission-ready), which includes the complete assessment evidence and compliant commit trailers, or submit the refreshed Git bundle. The bundle is generated after all commits with:

```powershell
git bundle create EventTicketBookingSystem.bundle codex/submission-ready
git bundle verify EventTicketBookingSystem.bundle
```
\n

## Deploy Gather as a Vercel Services project

The deployed application is available at [https://gatther.vercel.app/](https://gatther.vercel.app/). It is a separate Vercel project from Zeroth. The root `vercel.json` defines two independently built services: frontend (Vite) and backend (FastAPI). Requests to `/api` and `/api/*` go to FastAPI; other paths go to the frontend.

The browser calls the API through the public same-origin /api route. Neither service calls the other server-side, so no private service binding is needed.

Set these environment variables for the deployment:

- Backend: DATABASE_URL (Neon PostgreSQL URL), JWT_SECRET (unique random secret with at least 32 characters), ADMIN_EMAILS, and GOOGLE_CLIENT_ID.
- Frontend build: VITE_GOOGLE_CLIENT_ID (the same Google OAuth web client ID).
- Leave VITE_API_BASE_URL unset; the frontend uses the same-origin /api path.

After deployment, add the production Vercel origin to Google OAuth's Authorized JavaScript origins. Vercel project credentials and local .env files are not committed. The API normalizes standard PostgreSQL provider URLs to the installed psycopg SQLAlchemy driver.
