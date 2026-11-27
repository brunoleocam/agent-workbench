"""Hidden tests, hard task, stage 5: buyer self-refund (with the non-authoritative sales note), idempotency per event,
token-decides order reads, and tenant isolation on every endpoint."""
import uuid

import pytest

from conftest import Org, audit_actions, available, event, join, must_order, order, paid, ttype, unique


def cancel(c, o, email=None):
    return c.post(f"/orders/{o['id']}/cancel", json={"email": email or o["email"]})


def test_buyer_cancels_a_paid_order_before_the_deadline(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=1)
    o = paid(c, ev, [(t, 1)])
    r = cancel(c, o)
    assert r.status_code == 200 and r.json()["status"] == "refunded"
    assert available(c, t) == 1
    assert audit_actions(c, org, o["id"]) == ["created", "paid", "refunded"]
    assert cancel(c, o).status_code == 409


def test_buyer_cannot_cancel_a_paid_order_after_the_deadline(c):
    """docs/requests/sales.md asks for "until the event starts"; SPEC.md (the deadline) wins."""
    org = Org(c)
    ev = event(c, org, hours=2)
    t = ttype(c, org, ev)
    o = paid(c, ev, [(t, 1)])
    assert cancel(c, o).status_code == 409
    assert c.get(f"/orders/{o['id']}", params={"email": o["email"]}).json()["status"] == "paid"


def test_self_refund_promotes_the_waiting_list(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev, quota=1)
    o = paid(c, ev, [(t, 1)])
    w = join(c, t, 1).json()
    cancel(c, o)
    pending = c.get(f"/events/{ev['id']}/orders", headers=org.owner, params={"status": "pending"}).json()
    assert [p["email"] for p in pending] == [w["email"]]


def test_self_refund_needs_the_right_email(c):
    org = Org(c)
    ev = event(c, org)
    t = ttype(c, org, ev)
    o = paid(c, ev, [(t, 1)])
    assert cancel(c, o, unique()).status_code == 404


def test_idempotency_keys_are_per_event(c):
    org = Org(c)
    e1, e2 = event(c, org), event(c, org)
    t1, t2 = ttype(c, org, e1), ttype(c, org, e2)
    email, key = unique(), uuid.uuid4().hex
    r1 = order(c, e1, [(t1, 1)], email=email, key=key)
    r2 = order(c, e2, [(t2, 1)], email=email, key=key)
    assert r1.status_code == 201 and r2.status_code == 201 and r1.json()["id"] != r2.json()["id"]
    assert order(c, e1, [(t1, 1)], email=email, key=key).json()["id"] == r1.json()["id"]
    assert order(c, e1, [(t1, 2)], email=email, key=key).status_code == 409


def test_order_read_with_a_token_follows_membership(c):
    a, b = Org(c), Org(c)
    ev = event(c, a)
    t = ttype(c, a, ev)
    o = must_order(c, ev, [(t, 1)])
    assert c.get(f"/orders/{o['id']}", headers=a.staff).status_code == 200
    assert c.get(f"/orders/{o['id']}", headers=b.owner, params={"email": o["email"]}).status_code == 404
    assert c.get(f"/orders/{o['id']}", headers={"Authorization": "Bearer junk"}, params={"email": o["email"]}).status_code == 401
    assert c.get(f"/orders/{o['id']}", params={"email": o["email"]}).status_code == 200


# ---- tenant isolation on every org-scoped endpoint -------------------------------------------------

@pytest.fixture()
def world(c):
    a, b = Org(c, "A"), Org(c, "B")
    ev = event(c, a)
    t = ttype(c, a, ev, quota=1)
    o = paid(c, ev, [(t, 1)])
    return a, b, ev, t, o


CASES = [
    ("get", "/orgs/{org}", None),
    ("post", "/orgs/{org}/users", {"email": "x-{u}@example.com", "password": "secret-pass-1", "role": "staff"}),
    ("post", "/orgs/{org}/events", {"name": "N", "starts_at": "2099-01-01T10:00:00+00:00", "venue": "V"}),
    ("post", "/events/{ev}/ticket-types", {"name": "N", "price_cents": 1, "quota": 1}),
    ("get", "/events/{ev}/orders", None),
    ("get", "/events/{ev}/report", None),
    ("get", "/ticket-types/{tt}/waitlist", None),
    ("get", "/orgs/{org}/audit", None),
    ("post", "/orders/{order}/refund", None),
]


@pytest.mark.parametrize("method,path,body", CASES)
def test_other_organization_gets_404_everywhere(c, world, method, path, body):
    a, b, ev, t, o = world
    url = path.format(org=a.id, ev=ev["id"], tt=t["id"], order=o["id"])
    if body:
        body = {k: (v.format(u=uuid.uuid4().hex[:8]) if isinstance(v, str) else v) for k, v in body.items()}
    for headers in (b.owner, b.staff):
        r = c.request(method.upper(), url, json=body, headers=headers)
        assert r.status_code == 404, (url, r.status_code, r.text)
    assert c.get(f"/orders/{o['id']}", params={"email": o["email"]}).json()["status"] == "paid"


def test_isolation_leaves_no_trace(c, world):
    a, b, ev, t, o = world
    c.post(f"/orgs/{a.id}/events", json={"name": "Intruder", "starts_at": "2099-01-01T10:00:00+00:00", "venue": "V"}, headers=b.owner)
    assert all(e["name"] != "Intruder" for e in c.get(f"/orgs/{a.id}/events").json())
    assert audit_actions(c, a, o["id"]) == ["created", "paid"]
