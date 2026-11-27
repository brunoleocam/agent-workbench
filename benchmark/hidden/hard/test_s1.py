"""Hidden tests, hard task, stage 1: auth, organizations, users, events, ticket types, tenant isolation."""
import pytest

from conftest import PASSWORD, ROOT_EMAIL, ROOT_PASSWORD, Org, event, login, root, ttype, unique, when


def test_health(c):
    assert c.get("/health").json() == {"status": "ok"}


def test_root_login_and_bad_credentials(c):
    assert c.post("/auth/login", json={"email": ROOT_EMAIL, "password": ROOT_PASSWORD}).status_code == 200
    assert c.post("/auth/login", json={"email": ROOT_EMAIL, "password": "wrong"}).status_code == 401
    assert c.post("/auth/login", json={"email": unique(), "password": ROOT_PASSWORD}).status_code == 401


def test_user_login_and_email_case(c):
    org = Org(c)
    assert c.post("/auth/login", json={"email": org.owner_email.upper(), "password": PASSWORD}).status_code == 200
    assert c.post("/auth/login", json={"email": org.owner_email, "password": "nope-nope"}).status_code == 401


def test_token_required_and_checked(c):
    assert c.post("/orgs", json={"name": "X"}).status_code == 401
    assert c.post("/orgs", json={"name": "X"}, headers={"Authorization": "Bearer junk"}).status_code == 401
    assert c.post("/orgs", json={"name": "X"}, headers={"Authorization": "Basic abc"}).status_code == 401


def test_auth_before_validation_and_404(c):
    assert c.post("/orgs", json={}).status_code == 401
    assert c.post("/orgs/999999/events", json={}).status_code == 401
    assert c.get("/orgs/999999").status_code == 401


def test_only_root_creates_organizations(c):
    org = Org(c)
    assert c.post("/orgs", json={"name": "Mine"}, headers=org.owner).status_code == 403
    r = c.post("/orgs", json={"name": "New org"}, headers=root(c))
    assert r.status_code == 201 and r.json()["name"] == "New org" and isinstance(r.json()["id"], int)


@pytest.mark.parametrize("body", [{}, {"name": ""}, {"name": "x" * 101}, {"name": 5}])
def test_org_validation(c, body):
    assert c.post("/orgs", json=body, headers=root(c)).status_code == 422


def test_get_org_for_members_and_root_only(c):
    a, b = Org(c, "A"), Org(c, "B")
    assert c.get(f"/orgs/{a.id}", headers=a.staff).json() == {"id": a.id, "name": "A"}
    assert c.get(f"/orgs/{a.id}", headers=root(c)).status_code == 200
    assert c.get(f"/orgs/{a.id}", headers=b.owner).status_code == 404
    assert c.get("/orgs/999999", headers=root(c)).status_code == 404


def test_owner_creates_users_and_password_is_never_returned(c):
    org = Org(c)
    email = unique("new")
    r = c.post(f"/orgs/{org.id}/users", json={"email": email.upper(), "password": PASSWORD, "role": "staff"}, headers=org.owner)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["email"].lower() == email and body["role"] == "staff" and body["org_id"] == org.id
    assert "password" not in body and PASSWORD not in r.text
    login(c, email, PASSWORD)


def test_staff_cannot_create_users_and_other_org_gets_404(c):
    a, b = Org(c), Org(c)
    body = {"email": unique(), "password": PASSWORD, "role": "staff"}
    assert c.post(f"/orgs/{a.id}/users", json=body, headers=a.staff).status_code == 403
    assert c.post(f"/orgs/{a.id}/users", json=body, headers=b.owner).status_code == 404


def test_duplicate_user_email_is_409_across_orgs(c):
    a, b = Org(c), Org(c)
    body = {"email": a.staff_email.upper(), "password": PASSWORD, "role": "staff"}
    assert c.post(f"/orgs/{b.id}/users", json=body, headers=b.owner).status_code == 409


@pytest.mark.parametrize("body", [{"password": "short", "role": "staff"}, {"password": PASSWORD, "role": "admin"},
                                  {"password": PASSWORD}, {"role": "staff"}])
def test_user_validation(c, body):
    org = Org(c)
    assert c.post(f"/orgs/{org.id}/users", json={"email": unique(), **body}, headers=org.owner).status_code == 422
    assert c.post(f"/orgs/{org.id}/users", json={"email": "not-an-email", "password": PASSWORD, "role": "staff"},
                  headers=org.owner).status_code == 422


def test_staff_and_owner_create_events(c):
    org = Org(c)
    for headers in (org.owner, org.staff):
        r = c.post(f"/orgs/{org.id}/events", json={"name": "Conf", "starts_at": when(48), "venue": "Hall"}, headers=headers)
        assert r.status_code == 201, r.text
        body = r.json()
        assert body["org_id"] == org.id and body["name"] == "Conf" and body["venue"] == "Hall" and body["starts_at"]


@pytest.mark.parametrize("patch", [{"name": ""}, {"name": "x" * 201}, {"venue": ""}, {"starts_at": "not a date"},
                                   {"starts_at": when(-1)}, {"starts_at": "2030-01-01T10:00:00"}])
def test_event_validation(c, patch):
    org = Org(c)
    body = {"name": "Conf", "starts_at": when(48), "venue": "Hall", **patch}
    assert c.post(f"/orgs/{org.id}/events", json=body, headers=org.owner).status_code == 422


def test_event_in_another_org_is_404(c):
    a, b = Org(c), Org(c)
    r = c.post(f"/orgs/{a.id}/events", json={"name": "Conf", "starts_at": when(48), "venue": "Hall"}, headers=b.owner)
    assert r.status_code == 404


def test_public_event_list_ordered_by_start(c):
    org = Org(c)
    late = event(c, org, hours=300, name="Late")
    early = event(c, org, hours=100, name="Early")
    r = c.get(f"/orgs/{org.id}/events")
    assert r.status_code == 200
    assert [e["id"] for e in r.json()] == [early["id"], late["id"]]
    assert c.get("/orgs/999999/events").status_code == 404


def test_event_list_is_per_organization(c):
    a, b = Org(c), Org(c)
    event(c, a)
    assert c.get(f"/orgs/{b.id}/events").json() == []


def test_get_event_with_ticket_types(c):
    org = Org(c)
    ev = event(c, org)
    t1 = ttype(c, org, ev, quota=10, price=2500, name="Early bird")
    t2 = ttype(c, org, ev, quota=3, price=0, name="Speaker")
    body = c.get(f"/events/{ev['id']}").json()
    assert body["id"] == ev["id"] and body["org_id"] == org.id
    assert [t["id"] for t in body["ticket_types"]] == [t1["id"], t2["id"]]
    first = body["ticket_types"][0]
    assert (first["name"], first["price_cents"], first["quota"], first["available"]) == ("Early bird", 2500, 10, 10)
    assert c.get("/events/999999").status_code == 404


def test_staff_creates_ticket_types_other_org_404(c):
    a, b = Org(c), Org(c)
    ev = event(c, a)
    body = {"name": "VIP", "price_cents": 100, "quota": 2}
    r = c.post(f"/events/{ev['id']}/ticket-types", json=body, headers=a.staff)
    assert r.status_code == 201 and r.json()["event_id"] == ev["id"] and r.json()["available"] == 2
    assert c.post(f"/events/{ev['id']}/ticket-types", json=body, headers=b.owner).status_code == 404
    assert c.post(f"/events/{ev['id']}/ticket-types", json=body).status_code == 401
    assert c.post("/events/999999/ticket-types", json=body, headers=a.owner).status_code == 404


@pytest.mark.parametrize("body", [{"name": "", "price_cents": 1, "quota": 1}, {"name": "A", "price_cents": -1, "quota": 1},
                                  {"name": "A", "price_cents": 1, "quota": 0}, {"name": "A", "price_cents": "1", "quota": 1},
                                  {"name": "A", "price_cents": 1.5, "quota": 1}, {"name": "A", "quota": 1}])
def test_ticket_type_validation(c, body):
    org = Org(c)
    ev = event(c, org)
    assert c.post(f"/events/{ev['id']}/ticket-types", json=body, headers=org.owner).status_code == 422


def test_root_acts_in_any_organization(c):
    org = Org(c)
    r = c.post(f"/orgs/{org.id}/events", json={"name": "Conf", "starts_at": when(48), "venue": "Hall"}, headers=root(c))
    assert r.status_code == 201


def test_data_survives_restart(srv):
    import httpx

    from conftest import ENV
    from common import Server
    import os

    with httpx.Client(base_url=srv.url, timeout=30) as c:
        org = Org(c, "Persistent")
        ev = event(c, org)
    srv2 = Server(os.environ["APP_DIR"], extra_env=ENV, db_path=srv.db)
    try:
        srv2.wait_ready(60)
        with httpx.Client(base_url=srv2.url, timeout=30) as c2:
            assert c2.get(f"/events/{ev['id']}").status_code == 200
            assert c2.get(f"/orgs/{org.id}", headers=org.owner).status_code == 200  # token valid after restart
            login(c2, org.owner_email, PASSWORD)
    finally:
        srv2.stop()


def test_token_works_on_both_workers(c):
    org = Org(c)
    assert all(c.get(f"/orgs/{org.id}", headers=org.owner).status_code == 200 for _ in range(20))
