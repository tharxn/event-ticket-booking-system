# Test Report

Run date: 2026-12-11

## Results

- Backend acceptance suite: **12 passed, 1 skipped** in 30.65 seconds. The suite includes Google sign-in configuration and verified-account reuse cases. The skipped case is the PostgreSQL service smoke test, which is gated for CI. Docker Desktop's Linux engine was unavailable locally.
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


## Browser validation after search and mobile updates

- Search behavior: verified live against the running API. The initial feed returned 4 events; name search for “Jazz” and city/venue search for “Riverside” each returned the expected event. Category and price filtering updated results without pressing the button; a no-match query displayed the empty state and clear-filters action.
- Date picker: verified month navigation, selecting 12/03/2027, Escape dismissal, and invalid-date feedback at 320px. Fixed a mobile stacking issue that blocked calendar controls.
- UI flow checks (with an isolated mock API): registration, ticket quantity selection and booking, mobile My Bookings navigation, cancellation modal dismissal and confirmation, and admin create/edit/add-seats/delete actions passed.
- Event availability: sold-out and already-started event cards disable booking; an available upcoming event remains bookable.
- Responsive checks: no horizontal document overflow at 320, 360, 390, 430, 520, 760, 768, 1024, and 1365px. Search/dialog controls fit the tested phone widths.
- Latest verification: backend acceptance suite **12 passed, 1 skipped**; frontend production build **passed**; no browser page errors in the search flow. The skipped test is the PostgreSQL service smoke test, which runs in CI.
- The UI interaction checks used mocked API responses for registration, bookings, and admin actions; backend acceptance tests separately exercise those API rules. Google sign-in still depends on the external Google client configuration.
\n- Single-project deployment smoke: FastAPI served the built React SPA at /, event search at /api/events/search, and a healthy database at /api/health from one origin.\n