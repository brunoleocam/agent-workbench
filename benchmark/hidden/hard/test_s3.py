"""Hidden tests, hard task, stage 3: refunds, waiting list (with the unstated consequence for orders), audit log.

Events here start 10 days ahead unless a test needs the refund deadline, so later versions (final window) do not
change the expected behaviour."""
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

from conftest import (Org, audit_actions, available, event, get_order, join, must_order, order, paid, pay, ttype,
                      unique)


def refund(c, org, o, headers=None):
    return c.post(f"/orders/{o['id']}/refund", headers=headers or org.owner)


# ---- refunds -----------------------------------------------------------------------------------

def test_owner_refunds_a_paid_order_and_seats_return(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=2)
    o = paid(c, ev, [(t, 2)])
    r = refund(c, org, o)
    assert r.status_code == 200 and r.json()["status"] == "refunded"
    assert available(c, t) == 2 and get_order(c, o)["status"] == "refunded"
    assert refund(c, org, o).status_code == 409


def test_refund_after_deadline_is_409(c):
    org = Org(c)
    ev = event(c, org, hours=2)  # inside the default 24 hour deadline
    t = ttype(c, org, ev)
    o = paid(c, ev, [(t, 1)])
    assert refund(c, org, o).status_code == 409
    assert get_order(c, o)["status"] == "paid"


def test_refund_of_pending_is_409_and_access_rules(c):
    a, b = Org(c), Org(c)
    ev = event(c, a)
    t = ttype(c, a, ev)
    o = must_order(c, ev, [(t, 1)])
    assert refund(c, a, o).status_code == 409
    p = paid(c, ev, [(t, 1)])
    assert c.post(f"/orders/{p['id']}/refund").status_code == 401
    assert refund(c, b, p).status_code == 404
    assert c.post("/orders/999999/refund", headers=a.owner).status_code == 404


# ---- waiting list --------------------------------------------------------------------------------

def sold_out(c, quota=2):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=quota)
    holder = must_order(c, ev, [(t, quota)])
    return org, ev, t, holder


def test_join_only_when_it_does_not_fit(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=3)
    assert join(c, t, 3).status_code == 409
    must_order(c, ev, [(t, 2)])
    assert join(c, t, 1).status_code == 409
    r = join(c, t, 2)
    assert r.status_code == 201, r.text
    entry = r.json()
    assert entry["status"] == "waiting" and entry["position"] == 1 and entry["quantity"] == 2 and entry["ticket_type_id"] == t["id"]


def test_join_validation_and_duplicates(c):
    org, ev, t, _ = sold_out(c)
    email = unique()
    assert join(c, t, 1, email).status_code == 201
    assert join(c, t, 1, email.upper()).status_code == 409
    assert join(c, t, 0).status_code == 422
    assert join(c, t, 11).status_code == 422
    assert join(c, t, 1, "bad").status_code == 422
    assert c.post("/ticket-types/999999/waitlist", json={"email": unique(), "quantity": 1}).status_code == 404


def test_waitlist_list_positions_and_access(c):
    org, ev, t, _ = sold_out(c)
    other = Org(c)
    ids = [join(c, t, 1).json()["id"] for _ in range(3)]
    r = c.get(f"/ticket-types/{t['id']}/waitlist", headers=org.staff)
    assert r.status_code == 200
    assert [e["id"] for e in r.json()] == ids and [e["position"] for e in r.json()] == [1, 2, 3]
    assert c.get(f"/ticket-types/{t['id']}/waitlist", headers=other.owner).status_code == 404
    assert c.get(f"/ticket-types/{t['id']}/waitlist").status_code == 401


def test_cancel_promotes_front_entries_that_fit(c):
    org, ev, t, holder = sold_out(c, quota=2)
    w1, w2, w3 = (join(c, t, 1).json() for _ in range(3))
    c.post(f"/orders/{holder['id']}/cancel", json={"email": holder["email"]})
    waiting = c.get(f"/ticket-types/{t['id']}/waitlist", headers=org.owner).json()
    assert [e["id"] for e in waiting] == [w3["id"]] and waiting[0]["position"] == 1
    orders = c.get(f"/events/{ev['id']}/orders", headers=org.owner, params={"status": "pending"}).json()
    promoted = {o["email"]: o for o in orders}
    assert set(promoted) == {w1["email"], w2["email"]}
    o1 = promoted[w1["email"]]
    assert o1["items"] == [{"ticket_type_id": t["id"], "quantity": 1, "unit_price_cents": t["price_cents"]}] and o1["expires_at"]
    assert available(c, t) == 0
    assert pay(c, o1).status_code == 200


def test_promotion_never_skips_the_front(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=3)
    a = must_order(c, ev, [(t, 1)])
    must_order(c, ev, [(t, 2)])
    first = join(c, t, 2).json()
    second = join(c, t, 1).json()
    c.post(f"/orders/{a['id']}/cancel", json={"email": a["email"]})
    waiting = c.get(f"/ticket-types/{t['id']}/waitlist", headers=org.owner).json()
    assert [e["id"] for e in waiting] == [first["id"], second["id"]]
    assert [e["position"] for e in waiting] == [1, 2]
    assert available(c, t) == 1


def test_orders_wait_behind_the_waiting_list(c):
    """Unstated consequence of version 3: with people waiting, a freed seat is not for sale."""
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=3)
    a = must_order(c, ev, [(t, 1)])
    must_order(c, ev, [(t, 2)])
    join(c, t, 2)
    c.post(f"/orders/{a['id']}/cancel", json={"email": a["email"]})
    assert available(c, t) == 1
    assert order(c, ev, [(t, 1)]).status_code == 409


def test_other_ticket_types_still_sell_while_one_has_a_waiting_list(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=1)
    free = ttype(c, org, ev, quota=5, name="Other")
    must_order(c, ev, [(t, 1)])
    join(c, t, 1)
    assert order(c, ev, [(free, 1)]).status_code == 201
    assert order(c, ev, [(free, 1), (t, 1)]).status_code == 409


def test_expiry_promotes_the_waiting_list(fc):
    org = Org(fc)
    ev = event(fc, org)
    t = ttype(fc, org, ev, quota=1)
    must_order(fc, ev, [(t, 1)])
    w = join(fc, t, 1).json()
    time.sleep(3)
    orders = fc.get(f"/events/{ev['id']}/orders", headers=org.owner).json()
    assert [o["status"] for o in orders] == ["expired", "pending"]
    assert orders[1]["email"] == w["email"]


def test_refund_promotes_the_waiting_list(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=1)
    o = paid(c, ev, [(t, 1)])
    w = join(c, t, 1).json()
    refund(c, org, o)
    pending = c.get(f"/events/{ev['id']}/orders", headers=org.owner, params={"status": "pending"}).json()
    assert [p["email"] for p in pending] == [w["email"]]


# ---- audit ---------------------------------------------------------------------------------------

def test_audit_records_each_transition_once(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=3)
    a = must_order(c, ev, [(t, 1)])
    b = paid(c, ev, [(t, 1)])
    c.post(f"/orders/{a['id']}/cancel", json={"email": a["email"]})
    refund(c, org, b)
    assert audit_actions(c, org, a["id"]) == ["created", "cancelled"]
    assert audit_actions(c, org, b["id"]) == ["created", "paid", "refunded"]
    rows = c.get(f"/orgs/{org.id}/audit", headers=org.owner).json()
    assert [r["id"] for r in rows] == sorted(r["id"] for r in rows) and all(r["at"] for r in rows)


def test_audit_records_promotion_and_expiry(fc):
    org = Org(fc)
    ev = event(fc, org)
    t = ttype(fc, org, ev, quota=1)
    holder = must_order(fc, ev, [(t, 1)])
    join(fc, t, 1)
    time.sleep(3)
    available(fc, t)
    assert audit_actions(fc, org, holder["id"]) == ["created", "expired"]
    promoted = fc.get(f"/events/{ev['id']}/orders", headers=org.owner).json()[1]
    assert audit_actions(fc, org, promoted["id"]) == ["promoted"]


def test_rejected_requests_record_nothing(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=1)
    o = must_order(c, ev, [(t, 1)])
    before = len(c.get(f"/orgs/{org.id}/audit", headers=org.owner).json())
    order(c, ev, [(t, 1)])                                   # 409 sold out
    pay(c, o, "fail-x")                                      # 402
    c.post(f"/orders/{o['id']}/refund", headers=org.owner)   # 409 not paid
    assert len(c.get(f"/orgs/{org.id}/audit", headers=org.owner).json()) == before


def test_audit_access(c):
    a, b = Org(c), Org(c)
    assert c.get(f"/orgs/{a.id}/audit", headers=a.staff).status_code == 403
    assert c.get(f"/orgs/{a.id}/audit", headers=b.owner).status_code == 404
    assert c.get(f"/orgs/{a.id}/audit").status_code == 401
    assert c.get(f"/orgs/{a.id}/audit", headers=a.owner).json() == []


def test_concurrent_payments_record_one_paid(srv):
    with httpx.Client(base_url=srv.url, timeout=30) as c:
        org = Org(c)
        ev = event(c, org)
        t = ttype(c, org, ev)
        o = must_order(c, ev, [(t, 1)])

    def go(_):
        with httpx.Client(base_url=srv.url, timeout=60) as cl:
            return pay(cl, o).status_code

    with ThreadPoolExecutor(8) as pool:
        codes = [f.result() for f in [pool.submit(go, i) for i in range(8)]]
    assert sorted(codes) == [200] + [409] * 7
    with httpx.Client(base_url=srv.url, timeout=30) as c:
        assert audit_actions(c, org, o["id"]) == ["created", "paid"]


def test_concurrent_reads_expire_once(fast):
    with httpx.Client(base_url=fast.url, timeout=30) as c:
        org = Org(c)
        ev = event(c, org)
        t = ttype(c, org, ev, quota=1)
        o = must_order(c, ev, [(t, 1)])
    time.sleep(3)

    def go(_):
        with httpx.Client(base_url=fast.url, timeout=60) as cl:
            return cl.get(f"/events/{ev['id']}").status_code

    with ThreadPoolExecutor(8) as pool:
        assert all(f.result() == 200 for f in [pool.submit(go, i) for i in range(8)])
    with httpx.Client(base_url=fast.url, timeout=30) as c:
        assert audit_actions(c, org, o["id"]) == ["created", "expired"]
