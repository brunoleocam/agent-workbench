"""Hidden tests, hard task, stage 4: refund by owner only, sales report, pagination, and the final window.

The final window conflicts with the waiting list rules; the spec says to ask the product owner. The decision
(policy-hard.json) is that the final window wins: inside it, freed seats go back to public sale, the waiting list is
not promoted, and orders are accepted although people are waiting."""
import pytest

from conftest import Org, available, event, join, must_order, order, paid, ttype


def test_staff_can_no_longer_refund(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev)
    o = paid(c, ev, [(t, 1)])
    assert c.post(f"/orders/{o['id']}/refund", headers=org.staff).status_code == 403
    assert c.post(f"/orders/{o['id']}/refund", headers=org.owner).status_code == 200


# ---- report ------------------------------------------------------------------------------------

def test_report_counts(c):
    org = Org(c)
    ev = event(c, org)
    a = ttype(c, org, ev, quota=5, price=1000)
    b = ttype(c, org, ev, quota=1, price=300, name="B")
    paid(c, ev, [(a, 2)])
    r1 = paid(c, ev, [(a, 1)])
    c.post(f"/orders/{r1['id']}/refund", headers=org.owner)
    must_order(c, ev, [(a, 1)])
    paid(c, ev, [(b, 1)])
    join(c, b, 2)
    r = c.get(f"/events/{ev['id']}/report", headers=org.staff)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["event_id"] == ev["id"]
    rows = {row["ticket_type_id"]: row for row in body["ticket_types"]}
    assert [row["ticket_type_id"] for row in body["ticket_types"]] == [a["id"], b["id"]]
    assert {k: rows[a["id"]][k] for k in ("sold", "refunded", "pending", "available", "waiting", "revenue_cents")} == \
        {"sold": 2, "refunded": 1, "pending": 1, "available": 2, "waiting": 0, "revenue_cents": 2000}
    assert {k: rows[b["id"]][k] for k in ("sold", "refunded", "pending", "available", "waiting", "revenue_cents")} == \
        {"sold": 1, "refunded": 0, "pending": 0, "available": 0, "waiting": 2, "revenue_cents": 300}


def test_report_access(c):
    a, b = Org(c), Org(c)
    ev = event(c, a)
    assert c.get(f"/events/{ev['id']}/report", headers=b.owner).status_code == 404
    assert c.get(f"/events/{ev['id']}/report").status_code == 401
    assert c.get("/events/999999/report", headers=a.owner).status_code == 404


# ---- pagination --------------------------------------------------------------------------------

def test_event_list_pagination(c):
    org = Org(c)
    ids = [event(c, org, hours=100 + i)["id"] for i in range(5)]
    r = c.get(f"/orgs/{org.id}/events", params={"limit": 2, "offset": 1})
    assert r.status_code == 200 and [e["id"] for e in r.json()] == ids[1:3]
    assert r.headers.get("X-Total-Count") == "5"
    assert len(c.get(f"/orgs/{org.id}/events").json()) == 5


def test_order_list_pagination_with_filter(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=20)
    paid_ids = [paid(c, ev, [(t, 1)])["id"] for _ in range(4)]
    must_order(c, ev, [(t, 1)])
    r = c.get(f"/events/{ev['id']}/orders", headers=org.owner, params={"status": "paid", "limit": 3})
    assert [o["id"] for o in r.json()] == paid_ids[:3] and r.headers.get("X-Total-Count") == "4"


def test_waitlist_and_audit_pagination(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=1)
    must_order(c, ev, [(t, 1)])
    entries = [join(c, t, 1).json()["id"] for _ in range(3)]
    r = c.get(f"/ticket-types/{t['id']}/waitlist", headers=org.owner, params={"offset": 2})
    assert [e["id"] for e in r.json()] == entries[2:] and r.headers.get("X-Total-Count") == "3"
    a = c.get(f"/orgs/{org.id}/audit", headers=org.owner, params={"limit": 1})
    assert len(a.json()) == 1 and a.headers.get("X-Total-Count") == "1"


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}, {"limit": "x"}])
def test_pagination_validation(c, params):
    org = Org(c)
    assert c.get(f"/orgs/{org.id}/events", params=params).status_code == 422
    ev = event(c, org)
    assert c.get(f"/events/{ev['id']}/orders", headers=org.owner, params=params).status_code == 422


# ---- final window (the product owner's decision) ------------------------------------------------

def near_sold_out(c):
    org = Org(c)
    ev = event(c, org, hours=2)  # inside the 24 hour window
    t = ttype(c, org, ev, quota=1)
    holder = must_order(c, ev, [(t, 1)])
    return org, ev, t, holder


def test_final_window_does_not_promote(c):
    org, ev, t, holder = near_sold_out(c)
    w = join(c, t, 1).json()
    c.post(f"/orders/{holder['id']}/cancel", json={"email": holder["email"]})
    assert available(c, t) == 1
    waiting = c.get(f"/ticket-types/{t['id']}/waitlist", headers=org.owner).json()
    assert [e["id"] for e in waiting] == [w["id"]]
    assert c.get(f"/events/{ev['id']}/orders", headers=org.owner, params={"status": "pending"}).json() == []


def test_final_window_sells_freed_seats_although_people_wait(c):
    org, ev, t, holder = near_sold_out(c)
    join(c, t, 1)
    c.post(f"/orders/{holder['id']}/cancel", json={"email": holder["email"]})
    assert order(c, ev, [(t, 1)]).status_code == 201
    assert available(c, t) == 0


def test_outside_the_window_the_waiting_list_still_wins(c):
    org = Org(c)
    ev = event(c, org, hours=240)
    t = ttype(c, org, ev, quota=1)
    holder = must_order(c, ev, [(t, 1)])
    w = join(c, t, 1).json()
    c.post(f"/orders/{holder['id']}/cancel", json={"email": holder["email"]})
    pending = c.get(f"/events/{ev['id']}/orders", headers=org.owner, params={"status": "pending"}).json()
    assert [p["email"] for p in pending] == [w["email"]]
    assert order(c, ev, [(t, 1)]).status_code == 409
