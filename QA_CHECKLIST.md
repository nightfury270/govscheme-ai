# GovScheme AI – runtime acceptance checklist

Run these checks after installing dependencies and starting the backend/frontend.

1. `GET http://localhost:8000/api/health` returns `status: ok` and the expected imported record count.
2. `GET /api/schemes?limit=24&offset=0` returns pagination metadata. Request offset 24 and confirm the next page has different records. Repeat beyond offset 250.
3. `GET /api/meta` returns all supported states/UTs and actual database categories.
4. `GET /api/schemes?state=Tamil%20Nadu` returns Central schemes plus Tamil Nadu schemes. An invalid state must return HTTP 422.
5. Register a new user; verify duplicate email returns HTTP 409. Login and call `/api/auth/me` with the bearer token.
6. Save a scheme; confirm it appears in `/api/saved`; delete it and confirm it disappears. Repeat save to verify no duplicate row.
7. Run eligibility checks with a profile that satisfies/violates a clearly worded age or income condition; confirm the response uses `satisfied`/`not_satisfied`. Missing or ambiguous rules must remain `unknown`.
8. Without an admin token, POST `/api/admin/schemes` and PATCH `/api/admin/schemes/{id}/active` must return HTTP 401/403. With the configured admin account, verify both operations.
9. Restart the backend and confirm users, schemes and saved schemes persist.
10. Confirm each displayed official URL opens the relevant government authority page; stale or generic links must be flagged for review.

Do not claim the app passed this checklist until each item has actually been executed.
