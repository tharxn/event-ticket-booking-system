# Test Report

Run date: 2026-12-11

## Results

- Backend acceptance suite: **9 passed, 1 skipped** in 30.65 seconds. The suite includes Google sign-in configuration and verified-account reuse cases. The skipped case is the PostgreSQL service smoke test, which is gated for CI. Docker Desktop's Linux engine was unavailable locally.
- Backend lint: `ruff check app tests` — **passed**.
- Backend formatting: `ruff format --check backend/app backend/tests` — **passed**.
- Frontend production bundle: `npm run build` — **passed** with Vite 8.4.2.
- Production dependency audit: `npm audit --omit=dev` — **0 vulnerabilities**.
- Alembic migration: Google identity migration applied to the local SQLite demo database — **passed**. CI applies the migration to PostgreSQL before its health smoke test.
- Visual review: updated discovery page, animated hero, custom filter dropdowns, date calendar, brand mark, and sign-in modal were reviewed in the running browser. The desktop and mobile discovery PNGs and the Google sign-in setup PNG in `screenshots/` reflect this refresh. Admin and booking PNGs predate it.

The checked-in JUnit output is in `test-results.xml`. GitHub Actions runs the backend suite against PostgreSQL and builds the frontend on pushes and pull requests.

## Not run locally

Docker Compose was not started because Docker Desktop's Linux engine was unavailable. The optional live deployment was not created because no hosting account or public repository was supplied.

Google provider sign-in still needs a Google OAuth Web client ID. Add the local and deployed app origins as Authorized JavaScript origins in Google Cloud Console, then set `GOOGLE_CLIENT_ID` and `VITE_GOOGLE_CLIENT_ID` to the same value.
