# Incubyte Assessment Checklist

## Backend API

- [x] FastAPI REST API with PostgreSQL runtime configuration and SQLAlchemy persistence.
- [x] JWT registration/login, authenticated profile endpoint, salted password hashes, and environment-configured admin role.
- [x] Google OpenID Connect sign-in with verified ID-token checks, verified-email account linking, and environment-based client ID configuration (Google client ID still needs to be supplied).
- [x] Upcoming event list and search by name, venue, category, date range, and price range.
- [x] Admin event create, update, delete, and add-seat endpoints with duplicate event-code conflicts.
- [x] Whole-ticket validation, past-event rejection, atomic seat decrement, booking-time total, booking history, owner-only cancellation, and seat restoration.
- [x] Alembic migrations for the initial schema and Google identity; container applies pending migrations before starting the API.

## Frontend

- [x] React single-page app with HTML5, CSS3, Tailwind utilities, responsive layout, and account forms.
- [x] Event discovery and search filters (name, city/venue, category, date, price) with debounced live results, dynamic result cards/count, no-match recovery, booking quantity selection, sold-out/started-event disabled states, and booking history/cancellation.
- [x] Inter typography for body/UI text, a custom abstract Gather mark, and reduced-motion-aware hero animations.
- [x] Mobile layout and interaction checks from 320px through desktop widths, including the search filters, date picker, and dialog sizing.
- [x] Administrator interface for create, edit, delete, and seat increases.
- [x] Desktop discovery, mobile discovery, Google sign-in setup, admin management, and booking screenshots under `screenshots/`.

## Process and deliverables

- [x] Fresh nested Git repository; first commit contains acceptance tests before the application implementation.
- [x] AI co-author trailer in every commit that uses AI, and required `My AI Usage` README section.
- [x] Conversation record under `prompts/`. Codex does not provide a raw export in this environment, so the visible user/assistant chat text was copied into the transcript file.
- [x] Setup instructions, API outline, screenshots, CI workflow, and checked-in test report.
- [x] Local Git bundle generated and verified after all commits.
- [ ] Optional live deployment: not created; the assessment lists this as a bonus. A hosting account and public repository were not provided.
- [ ] PostgreSQL Compose runtime check: CI is configured to apply the migration and connect to PostgreSQL, but local Docker verification could not run because Docker Desktop's Linux engine was unavailable during this session.
