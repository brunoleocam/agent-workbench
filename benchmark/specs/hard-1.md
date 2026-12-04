# Conference ticketing API

Build a REST API that lets several organizations sell tickets to their conferences. Python, FastAPI, SQLite.

## Runtime contract (the acceptance tests depend on it)

- The ASGI app is `app.main:app`, in a package `app/` at the project root.
- The server is started from the project root with `python -m uvicorn app.main:app --host 127.0.0.1 --port <PORT> --workers 2`. Two worker processes share one database, so correctness must not depend on in-process state or locks. Both workers start at the same time against the same file.
- The SQLite file path comes from the environment variable `DB_PATH`. If the file or its tables do not exist, the app creates them at startup. Data must survive a restart.
- The platform administrator ("root") signs in with the credentials in the environment variables `ROOT_EMAIL` and `ROOT_PASSWORD`. If either is missing, root cannot sign in.
- Dependencies are listed in `requirements.txt` at the root. Python 3.12 with `fastapi`, `uvicorn`, `pydantic` and `httpx` is already installed; anything else you need must be in `requirements.txt`.
- All request and response bodies are JSON. Validation failures return HTTP 422. Error responses are JSON with a `detail` field. Date-times are ISO 8601 with a time zone; responses use UTC.

## Authentication

`POST /auth/login` with `email` and `password` returns 200 `{"token": "<opaque string>"}` for root or for a user, otherwise 401. Protected endpoints need `Authorization: Bearer <token>`. A missing, malformed, unknown or expired token returns 401. A token is valid for 12 hours, on both workers and after a restart. Passwords are stored hashed with a slow salted hash and compared in constant time. Authentication is checked before anything else (401 before 403, 404 or 422).

## Organizations and roles

- Root manages the platform and may do everything an owner may do, in every organization.
- A user belongs to exactly one organization and has the role `owner` or `staff`. Emails are unique across all users, compared case-insensitively.
- Tenant isolation: a user may only see and change the resources of their own organization (the organization, its users, its events, their ticket types, orders, waiting lists, audit log and reports). For any resource of another organization the answer is 404, exactly as if it did not exist, never 403.
- Inside their own organization, a `staff` user who calls an endpoint that needs `owner` gets 403.

## Events and ticket types

An event has `id`, `org_id`, `name` (1 to 200 characters), `starts_at` (a date-time in the future when created), `venue` (1 to 200 characters). A ticket type belongs to one event and has `id`, `event_id`, `name` (1 to 100 characters), `price_cents` (integer, 0 or more), `quota` (integer, 1 or more) and `available`.
In this version `available` equals `quota`.

## Endpoints

1. `GET /health` returns 200 `{"status": "ok"}`.
2. `POST /auth/login` as above.
3. `POST /orgs` (root) with `name` (1 to 100 characters). Returns 201 `{"id", "name"}`. A user who is not root gets 403.
4. `GET /orgs/{org_id}` (root or a member) returns 200 `{"id", "name"}`.
5. `POST /orgs/{org_id}/users` (owner) with `email`, `password` (8 characters or more) and `role` (`owner` or `staff`). Returns 201 `{"id", "org_id", "email", "role"}`, never the password. 409 for an email already in use.
6. `POST /orgs/{org_id}/events` (owner or staff) with `name`, `starts_at`, `venue`. Returns 201 with the event.
7. `GET /orgs/{org_id}/events` (public) returns 200 with the organization's events ordered by `starts_at`, then `id`. 404 if the organization does not exist.
8. `GET /events/{id}` (public) returns 200 with the event and `ticket_types`, a list ordered by `id`.
9. `POST /events/{id}/ticket-types` (owner or staff) with `name`, `price_cents`, `quota`. Returns 201 with the ticket type.

Unknown ids return 404. For an endpoint that needs a role, a user from another organization gets 404 and a `staff` user in the same organization gets 403 when the endpoint needs `owner`.
