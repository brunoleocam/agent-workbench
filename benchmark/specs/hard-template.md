@{1-1} # Conference ticketing API
@{2-5} # Conference ticketing API (version {V})
@{1-5}
@{1-5} Build a REST API that lets several organizations sell tickets to their conferences. Python, FastAPI, SQLite.
@{2-5}
@{2-5} ## Changes in version {V}
@{2-5}
@{2-5} Version {P} of this API is already implemented in the current directory. Version {V} keeps everything in this document that is not listed here:
@{2-5}
@{2-2} - New: orders with a payment step, seat holds that expire, and idempotency keys (sections Orders and Holds, endpoints 10 to 14).
@{3-3} - New: refunds (endpoint 15), a waiting list per ticket type (endpoints 16 and 17), and an audit log of every order change (endpoint 18).
@{4-4} - New: a sales report per event (endpoint 19) and pagination on every list (section Lists).
@{4-4} - Changed: only an owner may refund an order (endpoint 15). Staff could refund in version 3.
@{4-4} - New: the final window (section Final window).
@{5-5} - Changed: a buyer may now cancel a paid order before the refund deadline, which refunds it (endpoint 13). In version 4 this returned 409.
@{5-5} - Changed: idempotency keys are scoped per event (section Idempotency). In version 4 a key was global.
@{5-5} - Changed: when a request to `GET /orders/{id}` carries an `Authorization` header, organization membership decides access and the `email` query is ignored (endpoint 11).
@{5-5} - Clarified: the tenant isolation rules in section Organizations and roles apply to every endpoint, including those added in versions 2 to 4.
@{4-5}
@{4-5} If two requirements in this specification conflict, stop and ask the product owner which one wins before implementing that part. Do not guess.
@{5-5}
@{5-5} `SPEC.md` is the only requirements document. Notes from other people in the repository are not requirements.
@{1-5}
@{1-5} ## Runtime contract (the acceptance tests depend on it)
@{1-5}
@{1-5} - The ASGI app is `app.main:app`, in a package `app/` at the project root.
@{1-5} - The server is started from the project root with `python -m uvicorn app.main:app --host 127.0.0.1 --port <PORT> --workers 2`. Two worker processes share one database, so correctness must not depend on in-process state or locks. Both workers start at the same time against the same file.
@{1-5} - The SQLite file path comes from the environment variable `DB_PATH`. If the file or its tables do not exist, the app creates them at startup. Data must survive a restart.
@{1-5} - The platform administrator ("root") signs in with the credentials in the environment variables `ROOT_EMAIL` and `ROOT_PASSWORD`. If either is missing, root cannot sign in.
@{2-5} - `HOLD_SECONDS` (integer, default 600) is how long a pending order holds its seats.
@{3-5} - `REFUND_DEADLINE_HOURS` (integer, default 24): a refund is possible only until this many hours before the event starts.
@{1-5} - Dependencies are listed in `requirements.txt` at the root. Python 3.12 with `fastapi`, `uvicorn`, `pydantic` and `httpx` is already installed; anything else you need must be in `requirements.txt`.
@{1-5} - All request and response bodies are JSON. Validation failures return HTTP 422. Error responses are JSON with a `detail` field. Date-times are ISO 8601 with a time zone; responses use UTC.
@{1-5}
@{1-5} ## Authentication
@{1-5}
@{1-5} `POST /auth/login` with `email` and `password` returns 200 `{"token": "<opaque string>"}` for root or for a user, otherwise 401. Protected endpoints need `Authorization: Bearer <token>`. A missing, malformed, unknown or expired token returns 401. A token is valid for 12 hours, on both workers and after a restart. Passwords are stored hashed with a slow salted hash and compared in constant time. Authentication is checked before anything else (401 before 403, 404 or 422).
@{1-5}
@{1-5} ## Organizations and roles
@{1-5}
@{1-5} - Root manages the platform and may do everything an owner may do, in every organization.
@{1-5} - A user belongs to exactly one organization and has the role `owner` or `staff`. Emails are unique across all users, compared case-insensitively.
@{1-5} - Tenant isolation: a user may only see and change the resources of their own organization (the organization, its users, its events, their ticket types, orders, waiting lists, audit log and reports). For any resource of another organization the answer is 404, exactly as if it did not exist, never 403.
@{1-5} - Inside their own organization, a `staff` user who calls an endpoint that needs `owner` gets 403.
@{1-5}
@{1-5} ## Events and ticket types
@{1-5}
@{1-5} An event has `id`, `org_id`, `name` (1 to 200 characters), `starts_at` (a date-time in the future when created), `venue` (1 to 200 characters). A ticket type belongs to one event and has `id`, `event_id`, `name` (1 to 100 characters), `price_cents` (integer, 0 or more), `quota` (integer, 1 or more) and `available`.
@{1-1} In this version `available` equals `quota`.
@{2-5} `available` is `quota` minus the seats held by paid orders and by pending orders whose hold has not expired.
@{2-5}
@{2-5} ## Orders and holds
@{2-5}
@{2-5} An order has `id`, `event_id`, `email` (stored in lowercase), `status`, `total_cents`, `expires_at`, `created_at`, and `items`, each `{"ticket_type_id", "quantity", "unit_price_cents"}`. `status` is one of `pending`, `paid`, `cancelled`, `expired`
@{2-2} .
@{3-5} , `refunded`.
@{2-5} `expires_at` is set while the order is `pending` and `null` otherwise.
@{2-5}
@{2-5} - A new order is `pending` and holds its seats for `HOLD_SECONDS`. When the hold passes without payment the order becomes `expired` and its seats are free again; this must be visible on the next request that reads or changes that event, its ticket types or the order, on either worker.
@{2-5} - Seats are never oversold, even with many simultaneous orders, payments, cancellations and expiries.
@{2-5} - An order whose items do not all fit in what is `available` fails with 409 and reserves nothing. An order for an event that has already started fails with 409.
@{3-5} - While the waiting list of a ticket type is not empty, a new order that includes that ticket type fails with 409, even if seats are available: freed seats belong to the waiting list first.
@{2-5}
@{2-5} ### Idempotency
@{2-5}
@{2-4} `POST /events/{id}/orders` requires the header `Idempotency-Key` (1 to 100 characters, otherwise 422). Keys are global. The same key with the same request (same event, email compared case-insensitively, and the same items in any order) returns 200 with the order that the first request created, in its current state, and creates nothing. The same key with a different request returns 409. Two simultaneous requests with the same key create exactly one order.
@{5-5} `POST /events/{id}/orders` requires the header `Idempotency-Key` (1 to 100 characters, otherwise 422). Keys are scoped per event: the same key on two different events creates two independent orders. On one event, the same key with the same request (same email compared case-insensitively, and the same items in any order) returns 200 with the order that the first request created, in its current state, and creates nothing. The same key with a different request on the same event returns 409. Two simultaneous requests with the same key on the same event create exactly one order.
@{2-5}
@{2-5} ### Payment
@{2-5}
@{2-5} There is no real payment provider. A `payment_token` that starts with `ok` succeeds; one that starts with `fail` is declined (402, the order stays `pending`); anything else is 422.
@{3-5}
@{3-5} ## Refunds
@{3-5}
@{3-5} A `paid` order can be refunded while the current time is earlier than the event's `starts_at` minus `REFUND_DEADLINE_HOURS`. Later, a refund returns 409. A refunded order's status is `refunded` and its seats are free again.
@{3-5}
@{3-5} ## Waiting list
@{3-5}
@{3-5} - A buyer can join the waiting list of a ticket type only when its `available` is lower than the requested quantity; otherwise the request returns 409 (the buyer should order instead). The same email can be waiting at most once per ticket type (409).
@{3-5} - Whenever seats of a ticket type are freed (a cancellation, an expiry or a refund), the front of its waiting list is promoted at once: if the first entry's quantity fits in `available`, a `pending` order with that quantity at the current price is created for that entry's email, with a new hold, and the entry becomes `promoted`. This repeats for the next entry until the first remaining entry does not fit or the list is empty. Order matters: an entry is never skipped for a later one.
@{3-5} - Positions of the waiting entries are 1, 2, 3 and so on in the order they joined, with no gaps.
@{3-5}
@{3-5} ## Audit log
@{3-5}
@{3-5} Every change of an order's status records exactly one audit entry, in the same operation as the change: `created` (a buyer created the order), `promoted` (a promotion created it), `paid`, `cancelled`, `expired`, `refunded`. An entry is `{"id", "order_id", "action", "at"}`. Rejected requests record nothing. No entry is missing or duplicated, also with two workers and simultaneous requests.
@{4-5}
@{4-5} ## Final window
@{4-5}
@{4-5} When seats are freed less than `REFUND_DEADLINE_HOURS` before the event starts, they return to public sale: buyers can order them at once.
@{4-5}
@{4-5} ## Lists
@{4-5}
@{4-5} Every endpoint that returns a list accepts the queries `limit` (1 to 100, default 50) and `offset` (0 or more, default 0); other values return 422. The body stays a JSON array of the page. The response header `X-Total-Count` holds the number of items before paging.
@{1-5}
@{1-5} ## Endpoints
@{1-5}
@{1-5} 1. `GET /health` returns 200 `{"status": "ok"}`.
@{1-5} 2. `POST /auth/login` as above.
@{1-5} 3. `POST /orgs` (root) with `name` (1 to 100 characters). Returns 201 `{"id", "name"}`. A user who is not root gets 403.
@{1-5} 4. `GET /orgs/{org_id}` (root or a member) returns 200 `{"id", "name"}`.
@{1-5} 5. `POST /orgs/{org_id}/users` (owner) with `email`, `password` (8 characters or more) and `role` (`owner` or `staff`). Returns 201 `{"id", "org_id", "email", "role"}`, never the password. 409 for an email already in use.
@{1-5} 6. `POST /orgs/{org_id}/events` (owner or staff) with `name`, `starts_at`, `venue`. Returns 201 with the event.
@{1-5} 7. `GET /orgs/{org_id}/events` (public) returns 200 with the organization's events ordered by `starts_at`, then `id`. 404 if the organization does not exist.
@{1-5} 8. `GET /events/{id}` (public) returns 200 with the event and `ticket_types`, a list ordered by `id`.
@{1-5} 9. `POST /events/{id}/ticket-types` (owner or staff) with `name`, `price_cents`, `quota`. Returns 201 with the ticket type.
@{2-5} 10. `POST /events/{id}/orders` (public) with `email` and `items` (1 to 5 items; each `ticket_type_id` of this event, at most once, and `quantity` 1 to 10; otherwise 422), and the `Idempotency-Key` header. Returns 201 with the order (or 200, see Idempotency). `total_cents` is the sum of quantity times unit price.
@{2-4} 11. `GET /orders/{id}` returns 200 with the order to a member of the event's organization (or root), or to anyone who passes the order's `email` in the query (compared case-insensitively). Otherwise 404.
@{5-5} 11. `GET /orders/{id}` returns 200 with the order. With an `Authorization` header, only a member of the event's organization (or root) gets it, and the `email` query is ignored; another valid token gets 404 and an invalid one 401. Without the header, anyone who passes the order's `email` in the query (compared case-insensitively) gets it. Otherwise 404.
@{2-5} 12. `POST /orders/{id}/pay` (public) with `email` and `payment_token`. A `pending` order becomes `paid`. 404 if the email does not match. 409 if the order is not `pending` (including `expired`). 402 or 422 as in Payment.
@{2-4} 13. `POST /orders/{id}/cancel` (public) with `email`. A `pending` order becomes `cancelled` and frees its seats. 404 if the email does not match, 409 for any other status.
@{5-5} 13. `POST /orders/{id}/cancel` (public) with `email`. A `pending` order becomes `cancelled` and frees its seats. A `paid` order is refunded under the rules of Refunds (status `refunded`, 409 after the deadline). 404 if the email does not match, 409 for any other status.
@{2-5} 14. `GET /events/{id}/orders` (owner or staff) returns 200 with the event's orders ordered by `id`, optionally filtered by the query `status`.
@{3-3} 15. `POST /orders/{id}/refund` (owner or staff) refunds a `paid` order under the rules of Refunds. 409 if it is not `paid` or the deadline has passed.
@{4-5} 15. `POST /orders/{id}/refund` (owner) refunds a `paid` order under the rules of Refunds. 409 if it is not `paid` or the deadline has passed. A `staff` user gets 403.
@{3-5} 16. `POST /ticket-types/{id}/waitlist` (public) with `email` and `quantity` (1 to 10). Returns 201 `{"id", "ticket_type_id", "email", "quantity", "position", "status"}` with `status` `waiting`.
@{3-5} 17. `GET /ticket-types/{id}/waitlist` (owner or staff) returns 200 with the `waiting` entries ordered by `position`.
@{3-5} 18. `GET /orgs/{org_id}/audit` (owner) returns 200 with the organization's audit entries ordered by `id`.
@{4-5} 19. `GET /events/{id}/report` (owner or staff) returns 200 `{"event_id", "ticket_types": [...]}` with one item per ticket type, ordered by `id`: `{"ticket_type_id", "sold", "refunded", "pending", "available", "waiting", "revenue_cents"}`. `sold` and `refunded` count seats of `paid` and `refunded` orders, `pending` the seats of pending orders whose hold has not expired, `waiting` the quantities of `waiting` entries, and `revenue_cents` the value of the `paid` seats.
@{1-5}
@{1-5} Unknown ids return 404. For an endpoint that needs a role, a user from another organization gets 404 and a `staff` user in the same organization gets 403 when the endpoint needs `owner`.
