# Incubyte Assessment Checklist

## Backend API

- [x] FastAPI REST API with PostgreSQL runtime configuration and SQLAlchemy persistence.
- [x] JWT registration/login, authenticated profile endpoint, salted password hashes, and environment-configured admin role.
- [x] Google OpenID Connect sign-in with verified ID-token checks, verified-email account linking, and environment-based client ID configuration. Production Google sign-in was confirmed by the project owner.
- [x] The `ADMIN_EMAILS` allowlist is synchronized on login and authenticated requests, so adding or removing an email updates an existing account's role without manual database edits.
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
- [x] AI co-author trailer in every commit that uses AI on the `codex/submission-ready` submission branch, and required `My AI Usage` README section.
- [x] Complete visible user/assistant chat transcript under `prompts/codex-session.md`, including attachment references and chronological ordering. Internal reasoning and tool execution logs are not part of the chat transcript.
- [x] Setup instructions, API outline, screenshots, CI workflow, and checked-in test report.
- [x] Git bundle generated from the submission-ready branch and verified after all commits.
- [x] Optional live deployment is available at https://gatther.vercel.app/; the project owner confirmed production Google sign-in.
- [ ] Local PostgreSQL Compose runtime check remains unverified because Docker Desktop's Linux engine is unavailable. GitHub Actions is configured to apply migrations and run the PostgreSQL health smoke test.
