"""Hidden tests, hard task, stage 2: orders, holds and expiry, idempotency, payment."""
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

from conftest import Org, available, event, get_order, must_order, order, paid, pay, ttype, unique


def test_order_shape_total_and_hold(c):
    org = Org(c)
    ev = event(c, org)
    a, b = ttype(c, org, ev, quota=5, price=1000), ttype(c, org, ev, quota=5, price=250, name="Student")
    r = order(c, ev, [(a, 2), (b, 3)], email="Buyer@Example.com")
    assert r.status_code == 201, r.text
    o = r.json()
    assert o["status"] == "pending" and o["email"] == "buyer@example.com" and o["event_id"] == ev["id"]
    assert o["total_cents"] == 2 * 1000 + 3 * 250 and o["expires_at"] and o["created_at"]
    assert sorted((i["ticket_type_id"], i["quantity"], i["unit_price_cents"]) for i in o["items"]) == \
        sorted([(a["id"], 2, 1000), (b["id"], 3, 250)])
    assert available(c, a) == 3 and available(c, b) == 2


def test_idempotency_key_required(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev)
    body = {"email": unique(), "items": [{"ticket_type_id": t["id"], "quantity": 1}]}
    assert c.post(f"/events/{ev['id']}/orders", json=body).status_code == 422
    assert c.post(f"/events/{ev['id']}/orders", json=body, headers={"Idempotency-Key": "k" * 101}).status_code == 422


@pytest.mark.parametrize("items", [[], [{"ticket_type_id": 0, "quantity": 1}], "dup", "zero", "eleven", "six"])
def test_order_validation(c, items):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=50)
    other = ttype(c, org, event(c, org))
    if items == "dup":
        items = [{"ticket_type_id": t["id"], "quantity": 1}, {"ticket_type_id": t["id"], "quantity": 1}]
    elif items == "zero":
        items = [{"ticket_type_id": t["id"], "quantity": 0}]
    elif items == "eleven":
        items = [{"ticket_type_id": t["id"], "quantity": 11}]
    elif items == "six":
        items = [{"ticket_type_id": ttype(c, org, ev, name=f"T{i}")["id"], "quantity": 1} for i in range(6)]
    elif items and items[0]["ticket_type_id"] == 0:
        items = [{"ticket_type_id": other["id"], "quantity": 1}]  # a ticket type of another event
    r = c.post(f"/events/{ev['id']}/orders", json={"email": unique(), "items": items}, headers={"Idempotency-Key": uuid.uuid4().hex})
    assert r.status_code == 422, r.text
    assert available(c, t) == 50


def test_order_bad_email_422_unknown_event_404(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev)
    assert order(c, ev, [(t, 1)], email="nope").status_code == 422
    r = c.post("/events/999999/orders", json={"email": unique(), "items": [{"ticket_type_id": t["id"], "quantity": 1}]},
               headers={"Idempotency-Key": uuid.uuid4().hex})
    assert r.status_code == 404


def test_order_that_does_not_fit_reserves_nothing(c):
    org = Org(c)
    ev = event(c, org)
    a, b = ttype(c, org, ev, quota=5), ttype(c, org, ev, quota=1, name="B")
    assert order(c, ev, [(a, 2), (b, 2)]).status_code == 409
    assert available(c, a) == 5 and available(c, b) == 1


def test_pay_and_payment_tokens(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev)
    o = must_order(c, ev, [(t, 1)])
    assert pay(c, o, "fail-card").status_code == 402
    assert get_order(c, o)["status"] == "pending"
    assert pay(c, o, "weird").status_code == 422
    r = pay(c, o, "ok-123")
    assert r.status_code == 200 and r.json()["status"] == "paid" and r.json()["expires_at"] is None
    assert pay(c, o).status_code == 409
    assert c.post(f"/orders/{o['id']}/pay", json={"email": unique(), "payment_token": "ok"}).status_code == 404
    assert available(c, t) == 4


def test_cancel_pending_frees_seats_and_paid_cannot_cancel(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=2)
    o = must_order(c, ev, [(t, 2)])
    assert c.post(f"/orders/{o['id']}/cancel", json={"email": unique()}).status_code == 404
    r = c.post(f"/orders/{o['id']}/cancel", json={"email": o["email"].upper()})
    assert r.status_code == 200 and r.json()["status"] == "cancelled" and r.json()["expires_at"] is None
    assert available(c, t) == 2
    assert c.post(f"/orders/{o['id']}/cancel", json={"email": o["email"]}).status_code == 409
    assert pay(c, o).status_code == 409


def test_get_order_by_email_or_member(c):
    a, b = Org(c), Org(c)
    ev = event(c, a)
    t = ttype(c, a, ev)
    o = must_order(c, ev, [(t, 1)])
    assert c.get(f"/orders/{o['id']}", params={"email": o["email"].upper()}).status_code == 200
    assert c.get(f"/orders/{o['id']}", params={"email": unique()}).status_code == 404
    assert c.get(f"/orders/{o['id']}").status_code == 404
    assert c.get(f"/orders/{o['id']}", headers=a.staff).status_code == 200
    assert c.get("/orders/999999", params={"email": o["email"]}).status_code == 404


def test_order_list_for_members(c):
    a, b = Org(c), Org(c)
    ev = event(c, a)
    t = ttype(c, a, ev, quota=10)
    o1 = must_order(c, ev, [(t, 1)])
    o2 = paid(c, ev, [(t, 1)])
    r = c.get(f"/events/{ev['id']}/orders", headers=a.staff)
    assert r.status_code == 200 and [o["id"] for o in r.json()] == [o1["id"], o2["id"]]
    assert [o["id"] for o in c.get(f"/events/{ev['id']}/orders", params={"status": "paid"}, headers=a.owner).json()] == [o2["id"]]
    assert c.get(f"/events/{ev['id']}/orders", headers=b.owner).status_code == 404
    assert c.get(f"/events/{ev['id']}/orders").status_code == 401


def test_event_already_started_rejects_orders(srv):
    # an event that starts in 3 seconds; after that, orders fail with 409
    with httpx.Client(base_url=srv.url, timeout=30) as c:
        org = Org(c)
        ev = event(c, org, hours=3 / 3600)
        t = ttype(c, org, ev)
        time.sleep(4)
        assert order(c, ev, [(t, 1)]).status_code == 409


# ---- idempotency --------------------------------------------------------------------------

def test_same_key_same_request_returns_the_same_order(c):
    org = Org(c)
    ev = event(c, org)
    a, b = ttype(c, org, ev, quota=10), ttype(c, org, ev, quota=10, name="B")
    email = unique()
    first = order(c, ev, [(a, 1), (b, 2)], email=email, key="key-1-" + email)
    assert first.status_code == 201
    again = order(c, ev, [(b, 2), (a, 1)], email=email.upper(), key="key-1-" + email)
    assert again.status_code == 200 and again.json()["id"] == first.json()["id"]
    assert available(c, a) == 9 and available(c, b) == 8


def test_same_key_reflects_current_state(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev)
    email, key = unique(), uuid.uuid4().hex
    o = order(c, ev, [(t, 1)], email=email, key=key).json()
    pay(c, o)
    assert order(c, ev, [(t, 1)], email=email, key=key).json()["status"] == "paid"


def test_same_key_different_request_is_409(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=10)
    email, key = unique(), uuid.uuid4().hex
    assert order(c, ev, [(t, 1)], email=email, key=key).status_code == 201
    assert order(c, ev, [(t, 2)], email=email, key=key).status_code == 409
    assert order(c, ev, [(t, 1)], email=unique(), key=key).status_code == 409
    assert available(c, t) == 9


def test_concurrent_same_key_creates_one_order(srv):
    with httpx.Client(base_url=srv.url, timeout=30) as c:
        org = Org(c)
        ev = event(c, org)
        t = ttype(c, org, ev, quota=10)
    email, key = unique(), uuid.uuid4().hex

    def go(_):
        with httpx.Client(base_url=srv.url, timeout=60) as cl:
            r = order(cl, ev, [(t, 1)], email=email, key=key)
            return r.status_code, r.json().get("id")

    with ThreadPoolExecutor(10) as pool:
        results = [f.result() for f in [pool.submit(go, i) for i in range(10)]]
    assert sorted(code for code, _ in results) == [200] * 9 + [201]
    assert len({i for _, i in results}) == 1
    with httpx.Client(base_url=srv.url, timeout=30) as c:
        assert available(c, t) == 9


# ---- concurrency and expiry -------------------------------------------------------------------

def test_no_overselling_under_concurrent_orders(srv):
    with httpx.Client(base_url=srv.url, timeout=30) as c:
        org = Org(c)
        ev = event(c, org)
        t = ttype(c, org, ev, quota=7)

    def go(i):
        with httpx.Client(base_url=srv.url, timeout=60) as cl:
            return order(cl, ev, [(t, 1)]).status_code

    with ThreadPoolExecutor(16) as pool:
        codes = [f.result() for f in [pool.submit(go, i) for i in range(30)]]
    assert codes.count(201) == 7 and codes.count(409) == 23
    with httpx.Client(base_url=srv.url, timeout=30) as c:
        assert available(c, t) == 0


def test_hold_expires_and_frees_seats(fc):
    org = Org(fc)
    ev = event(fc, org)
    t = ttype(fc, org, ev, quota=2)
    o = must_order(fc, ev, [(t, 2)])
    assert order(fc, ev, [(t, 1)]).status_code == 409
    time.sleep(3)
    assert available(fc, t) == 2
    got = get_order(fc, o)
    assert got["status"] == "expired" and got["expires_at"] is None
    assert pay(fc, o).status_code == 409
    assert fc.post(f"/orders/{o['id']}/cancel", json={"email": o["email"]}).status_code == 409
    assert order(fc, ev, [(t, 2)]).status_code == 201


def test_paid_order_does_not_expire(fc):
    org = Org(fc)
    ev = event(fc, org)
    t = ttype(fc, org, ev, quota=1)
    o = paid(fc, ev, [(t, 1)])
    time.sleep(3)
    assert get_order(fc, o)["status"] == "paid" and available(fc, t) == 0


def test_expired_order_seen_by_order_creation_without_a_read(fc):
    org = Org(fc)
    ev = event(fc, org)
    t = ttype(fc, org, ev, quota=1)
    must_order(fc, ev, [(t, 1)])
    time.sleep(3)
    assert order(fc, ev, [(t, 1)]).status_code == 201  # creation itself must see the expiry
