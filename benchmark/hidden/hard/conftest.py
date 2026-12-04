"""Fixtures and helpers for the hidden tests of the hard task. Never copied into a run workspace."""
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import Server  # noqa: E402

ROOT_EMAIL, ROOT_PASSWORD = "root@platform.test", "Root-pass-9!"
ENV = {"ROOT_EMAIL": ROOT_EMAIL, "ROOT_PASSWORD": ROOT_PASSWORD, "HOLD_SECONDS": None, "REFUND_DEADLINE_HOURS": None}
PASSWORD = "secret-pass-1"


def start(extra=None):
    s = Server(os.environ["APP_DIR"], extra_env={**ENV, **(extra or {})})
    s.wait_ready(60)
    return s


@pytest.fixture(scope="module")
def srv():
    s = start()
    yield s
    s.stop()


@pytest.fixture(scope="module")
def fast():
    """A second server whose holds expire after 2 seconds."""
    s = start({"HOLD_SECONDS": "2"})
    yield s
    s.stop()


@pytest.fixture()
def c(srv):
    with httpx.Client(base_url=srv.url, timeout=30) as client:
        yield client


@pytest.fixture()
def fc(fast):
    with httpx.Client(base_url=fast.url, timeout=30) as client:
        yield client


def unique(prefix="u"):
    return f"{prefix}-{uuid.uuid4().hex[:10]}@example.com"


def login(c, email, password):
    r = c.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def root(c):
    return login(c, ROOT_EMAIL, ROOT_PASSWORD)


class Org:
    """An organization with one owner and one staff user."""

    def __init__(self, c, name="Org"):
        self.root = root(c)
        r = c.post("/orgs", json={"name": name}, headers=self.root)
        assert r.status_code == 201, r.text
        self.id = r.json()["id"]
        self.owner_email, self.staff_email = unique("owner"), unique("staff")
        for email, role in ((self.owner_email, "owner"), (self.staff_email, "staff")):
            r = c.post(f"/orgs/{self.id}/users", json={"email": email, "password": PASSWORD, "role": role}, headers=self.root)
            assert r.status_code == 201, r.text
        self.owner = login(c, self.owner_email, PASSWORD)
        self.staff = login(c, self.staff_email, PASSWORD)


def when(hours):
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()


def event(c, org, hours=240, name="Conf"):
    r = c.post(f"/orgs/{org.id}/events", json={"name": name, "starts_at": when(hours), "venue": "Hall A"}, headers=org.owner)
    assert r.status_code == 201, r.text
    return r.json()


def ttype(c, org, ev, quota=5, price=1000, name="Standard"):
    r = c.post(f"/events/{ev['id']}/ticket-types", json={"name": name, "price_cents": price, "quota": quota}, headers=org.owner)
    assert r.status_code == 201, r.text
    return r.json()


def order(c, ev, items, email=None, key=None):
    """items: [(ticket_type, quantity)] -> response."""
    body = {"email": email or unique("buyer"), "items": [{"ticket_type_id": t["id"], "quantity": q} for t, q in items]}
    return c.post(f"/events/{ev['id']}/orders", json=body, headers={"Idempotency-Key": key or uuid.uuid4().hex})


def must_order(c, ev, items, email=None):
    r = order(c, ev, items, email)
    assert r.status_code == 201, r.text
    return r.json()


def pay(c, o, token="ok-1"):
    return c.post(f"/orders/{o['id']}/pay", json={"email": o["email"], "payment_token": token})


def paid(c, ev, items, email=None):
    o = must_order(c, ev, items, email)
    r = pay(c, o)
    assert r.status_code == 200, r.text
    return r.json()


def available(c, tt):
    ev = c.get(f"/events/{tt['event_id']}").json()
    return next(t["available"] for t in ev["ticket_types"] if t["id"] == tt["id"])


def get_order(c, o):
    r = c.get(f"/orders/{o['id']}", params={"email": o["email"]})
    assert r.status_code == 200, r.text
    return r.json()


def join(c, tt, quantity=1, email=None):
    return c.post(f"/ticket-types/{tt['id']}/waitlist", json={"email": email or unique("wait"), "quantity": quantity})


def audit_actions(c, org, order_id):
    r = c.get(f"/orgs/{org.id}/audit", headers=org.owner, params={"limit": 100} if False else None)
    assert r.status_code == 200, r.text
    return [a["action"] for a in r.json() if a["order_id"] == order_id]
