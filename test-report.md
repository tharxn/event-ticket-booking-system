# Test Report

Run date: 2026-12-11

## Current verification

- Backend acceptance suite: **13 passed, 1 skipped**. Coverage includes account registration/login, admin authorization and role synchronization, Google sign-in configuration/account linking, event management/search, booking inventory, price snapshots, ownership, cancellation, and inventory restoration.
- Backend lint: `ruff check --no-cache app tests` — **passed**.
- Backend formatting: `ruff format --check --no-cache app tests` — **passed**.
- Frontend production bundle: `npm run build` — **passed** (Vite 8.4.2).
- PostgreSQL service smoke: **skipped locally** because Docker Desktop's Linux engine is unavailable. CI is configured to run migrations and this smoke test against PostgreSQL 17.
- Production authentication: project owner confirmed Google sign-in succeeds on the deployed application.

The skipped local test is the CI-only PostgreSQL service check. The backend acceptance suite uses isolated SQLite databases. The test run emitted one upstream Starlette/httpx deprecation warning; it did not affect test results.

## Previous browser verification

- Search was checked against the running API for name, venue/city, category, price, and date filters, including the no-results state.
- Booking/cancellation and administrator interactions were checked with isolated mock API responses; backend acceptance tests separately exercise the corresponding API rules.
- Responsive layouts were checked at widths from 320px through desktop, including the date picker and dialogs. No horizontal overflow was observed at the recorded breakpoints.
- Desktop/mobile discovery and account/admin/booking screenshots are in `screenshots/`.

## Dependency audit

The previous production dependency audit reported **0 vulnerabilities**. No frontend dependencies changed during the current role synchronization fix.

## Evidence and deployment

- GitHub Actions is configured to run the backend suite with PostgreSQL and build the frontend on pushes and pull requests. This report does not claim a fresh remote Actions run; check the repository's Actions page for the latest hosted run.
- The app is deployed at [https://gatther.vercel.app/](https://gatther.vercel.app/). Google sign-in success was confirmed by the project owner.
- Neon does not automatically seed sample events. Add upcoming events through **Manage Events** so the Discover page has content for a reviewer.
