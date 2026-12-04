"""Reference implementation of the hard task, used ONLY to validate the hidden tests. Never given to an agent.

REF_STAGE=1..5 (default 5) selects the version of the spec it follows. The conflict of version 4 (final window
against the waiting list) follows the product owner's decision in policy-hard.json: inside the final window freed
seats return to public sale, the waiting list is not promoted, and orders are allowed although people are waiting.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StrictInt, field_validator

STAGE = int(os.environ.get("REF_STAGE", "5"))
DB = os.environ.get("DB_PATH", "tickets.db")
HOLD = int(os.environ.get("HOLD_SECONDS", "600"))
DEADLINE_H = int(os.environ.get("REFUND_DEADLINE_HOURS", "24"))
TOKEN_TTL = 12 * 3600
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
app = FastAPI()


# ---- storage -------------------------------------------------------------------------

def conn():
    c = sqlite3.connect(DB, timeout=30, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout=30000")
    return c


SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS orgs(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT, org_id INTEGER NOT NULL, email TEXT NOT NULL UNIQUE,
  pw TEXT NOT NULL, role TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT, org_id INTEGER NOT NULL, name TEXT NOT NULL,
  starts_at REAL NOT NULL, venue TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ttypes(id INTEGER PRIMARY KEY AUTOINCREMENT, event_id INTEGER NOT NULL, name TEXT NOT NULL,
  price INTEGER NOT NULL, quota INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT, event_id INTEGER NOT NULL, email TEXT NOT NULL,
  status TEXT NOT NULL, total INTEGER NOT NULL, expires REAL, created REAL NOT NULL, idem TEXT, idem_hash TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS order_idem ON orders(idem) WHERE idem IS NOT NULL;
CREATE TABLE IF NOT EXISTS items(order_id INTEGER NOT NULL, tt_id INTEGER NOT NULL, qty INTEGER NOT NULL, price INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS waitlist(id INTEGER PRIMARY KEY AUTOINCREMENT, tt_id INTEGER NOT NULL, email TEXT NOT NULL,
  qty INTEGER NOT NULL, status TEXT NOT NULL, order_id INTEGER);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, org_id INTEGER NOT NULL, order_id INTEGER NOT NULL,
  action TEXT NOT NULL, at REAL NOT NULL);
"""


def init_db():
    c = conn()
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript(SCHEMA)
    c.execute("INSERT OR IGNORE INTO meta(k, v) VALUES('secret', ?)", (secrets.token_hex(32),))
    c.close()


for _attempt in range(40):  # both workers start together; the loser waits for the lock
    try:
        init_db()
        break
    except sqlite3.OperationalError:
        time.sleep(0.25)
else:
    init_db()


class Tx:
    """BEGIN IMMEDIATE ... COMMIT, rollback on any exception."""

    def __enter__(self):
        self.c = conn()
        self.c.execute("BEGIN IMMEDIATE")
        return self.c

    def __exit__(self, kind, *_):
        if kind is None:
            self.c.execute("COMMIT")
        elif self.c.in_transaction:
            self.c.execute("ROLLBACK")
        self.c.close()
        return False


def now():
    return time.time()


def iso(ts):
    return None if ts is None else datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


# ---- auth ----------------------------------------------------------------------------

def secret():
    c = conn()
    try:
        return c.execute("SELECT v FROM meta WHERE k='secret'").fetchone()[0].encode()
    finally:
        c.close()


def hash_pw(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    return salt.hex() + ":" + hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000).hex()


def check_pw(password, stored):
    salt, digest = stored.split(":")
    return hmac.compare_digest(hash_pw(password, bytes.fromhex(salt)).split(":")[1], digest)


def make_token(uid):
    body = f"{uid}.{int(now()) + TOKEN_TTL}"
    sig = hmac.new(secret(), body.encode(), hashlib.sha256).hexdigest()
    return base64.urlsafe_b64encode(f"{body}.{sig}".encode()).decode()


def principal(authorization):
    """{'root': bool, 'org': id|None, 'role': str} or 401."""
    try:
        scheme, tok = (authorization or "").split(" ", 1)
        if scheme != "Bearer":
            raise ValueError
        uid, exp, sig = base64.urlsafe_b64decode(tok.encode()).decode().split(".")
        good = hmac.new(secret(), f"{uid}.{exp}".encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, good) or int(exp) < now():
            raise ValueError
    except Exception:
        raise HTTPException(401, "unauthorized")
    if uid == "0":
        return {"root": True, "org": None, "role": "owner"}
    c = conn()
    try:
        u = c.execute("SELECT * FROM users WHERE id=?", (int(uid),)).fetchone()
    finally:
        c.close()
    if not u:
        raise HTTPException(401, "unauthorized")
    return {"root": False, "org": u["org_id"], "role": u["role"]}


def member(p, org_id, owner=False):
    if not p["root"] and p["org"] != org_id:
        raise HTTPException(404, "not found")
    if owner and p["role"] != "owner":
        raise HTTPException(403, "owner only")


# ---- models --------------------------------------------------------------------------

class Login(BaseModel):
    email: str
    password: str


class OrgIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class UserIn(BaseModel):
    email: str
    password: str = Field(min_length=8)
    role: str

    @field_validator("email")
    @classmethod
    def mail(cls, v):
        if not EMAIL.match(v):
            raise ValueError("invalid email")
        return v.lower()

    @field_validator("role")
    @classmethod
    def known(cls, v):
        if v not in ("owner", "staff"):
            raise ValueError("role must be owner or staff")
        return v


class EventIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    starts_at: datetime
    venue: str = Field(min_length=1, max_length=200)

    @field_validator("starts_at")
    @classmethod
    def future(cls, v):
        if v.tzinfo is None:
            raise ValueError("time zone required")
        if v.timestamp() <= now():
            raise ValueError("must be in the future")
        return v


class TTypeIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price_cents: StrictInt = Field(ge=0)
    quota: StrictInt = Field(ge=1)


class ItemIn(BaseModel):
    ticket_type_id: StrictInt
    quantity: StrictInt = Field(ge=1, le=10)


class OrderIn(BaseModel):
    email: str
    items: List[ItemIn] = Field(min_length=1, max_length=5)

    @field_validator("email")
    @classmethod
    def mail(cls, v):
        if not EMAIL.match(v):
            raise ValueError("invalid email")
        return v.lower()

    @field_validator("items")
    @classmethod
    def distinct(cls, v):
        if len({i.ticket_type_id for i in v}) != len(v):
            raise ValueError("ticket type listed twice")
        return v


class EmailIn(BaseModel):
    email: str


class PayIn(BaseModel):
    email: str
    payment_token: str


class WaitIn(BaseModel):
    email: str
    quantity: StrictInt = Field(ge=1, le=10)

    @field_validator("email")
    @classmethod
    def mail(cls, v):
        if not EMAIL.match(v):
            raise ValueError("invalid email")
        return v.lower()


# ---- domain helpers --------------------------------------------------------------------

def audit(c, order_id, action):
    if STAGE >= 3:
        org = c.execute("SELECT e.org_id FROM orders o JOIN events e ON e.id=o.event_id WHERE o.id=?", (order_id,)).fetchone()[0]
        c.execute("INSERT INTO audit(org_id, order_id, action, at) VALUES(?,?,?,?)", (org, order_id, action, now()))


def held(c, tt_id):
    return c.execute("""SELECT COALESCE(SUM(i.qty),0) FROM items i JOIN orders o ON o.id=i.order_id
        WHERE i.tt_id=? AND (o.status='paid' OR (o.status='pending' AND o.expires>?))""", (tt_id, now())).fetchone()[0]


def available(c, tt):
    return tt["quota"] - held(c, tt["id"])


def in_final_window(ev):
    return STAGE >= 4 and now() >= ev["starts_at"] - DEADLINE_H * 3600


def waiting(c, tt_id):
    return c.execute("SELECT * FROM waitlist WHERE tt_id=? AND status='waiting' ORDER BY id", (tt_id,)).fetchall()


def promote(c, event_id):
    if STAGE < 3:
        return
    ev = c.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    if in_final_window(ev):
        return  # product owner's decision: inside the final window freed seats return to public sale
    for tt in c.execute("SELECT * FROM ttypes WHERE event_id=? ORDER BY id", (event_id,)).fetchall():
        for entry in waiting(c, tt["id"]):
            if entry["qty"] > available(c, tt):
                break
            t = now()
            cur = c.execute("INSERT INTO orders(event_id,email,status,total,expires,created) VALUES(?,?,?,?,?,?)",
                            (event_id, entry["email"], "pending", entry["qty"] * tt["price"], t + HOLD, t))
            c.execute("INSERT INTO items VALUES(?,?,?,?)", (cur.lastrowid, tt["id"], entry["qty"], tt["price"]))
            c.execute("UPDATE waitlist SET status='promoted', order_id=? WHERE id=?", (cur.lastrowid, entry["id"]))
            audit(c, cur.lastrowid, "promoted")


def sweep(c, event_id):
    """Expire the event's pending orders whose hold passed, then promote. Runs inside a write transaction."""
    rows = c.execute("SELECT id FROM orders WHERE event_id=? AND status='pending' AND expires<=?", (event_id, now())).fetchall()
    for r in rows:
        c.execute("UPDATE orders SET status='expired', expires=NULL WHERE id=?", (r["id"],))
        audit(c, r["id"], "expired")
    if rows:
        promote(c, event_id)


def event_or_404(c, event_id):
    e = c.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    if not e:
        raise HTTPException(404, "event not found")
    return e


def order_or_404(c, order_id):
    o = c.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    if not o:
        raise HTTPException(404, "order not found")
    return o


def tt_out(c, tt):
    return {"id": tt["id"], "event_id": tt["event_id"], "name": tt["name"], "price_cents": tt["price"],
            "quota": tt["quota"], "available": available(c, tt) if STAGE >= 2 else tt["quota"]}


def event_out(e):
    return {"id": e["id"], "org_id": e["org_id"], "name": e["name"], "starts_at": iso(e["starts_at"]), "venue": e["venue"]}


def order_out(c, o):
    items = c.execute("SELECT * FROM items WHERE order_id=? ORDER BY tt_id", (o["id"],)).fetchall()
    return {"id": o["id"], "event_id": o["event_id"], "email": o["email"], "status": o["status"], "total_cents": o["total"],
            "expires_at": iso(o["expires"]) if o["status"] == "pending" else None, "created_at": iso(o["created"]),
            "items": [{"ticket_type_id": i["tt_id"], "quantity": i["qty"], "unit_price_cents": i["price"]} for i in items]}


def page(rows, limit, offset, response):
    if STAGE < 4:
        return rows
    response.headers["X-Total-Count"] = str(len(rows))
    return rows[offset: offset + limit]


LIMIT = Query(50, ge=1, le=100)
OFFSET = Query(0, ge=0)


def refundable(c, o):
    ev = event_or_404(c, o["event_id"])
    if o["status"] != "paid" or now() >= ev["starts_at"] - DEADLINE_H * 3600:
        raise HTTPException(409, "cannot refund")
    c.execute("UPDATE orders SET status='refunded' WHERE id=?", (o["id"],))
    audit(c, o["id"], "refunded")
    promote(c, o["event_id"])


# ---- endpoints: version 1 --------------------------------------------------------------

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/login")
def login(b: Login):
    root_email, root_pw = os.environ.get("ROOT_EMAIL"), os.environ.get("ROOT_PASSWORD")
    if root_email and root_pw and hmac.compare_digest(b.email.lower().encode(), root_email.lower().encode()) \
            and hmac.compare_digest(b.password.encode(), root_pw.encode()):
        return {"token": make_token(0)}
    c = conn()
    try:
        u = c.execute("SELECT * FROM users WHERE email=?", (b.email.lower(),)).fetchone()
    finally:
        c.close()
    if not u or not check_pw(b.password, u["pw"]):
        raise HTTPException(401, "invalid credentials")
    return {"token": make_token(u["id"])}


@app.post("/orgs", status_code=201)
async def create_org(request: Request, authorization: Optional[str] = Header(default=None)):
    p = principal(authorization)
    if not p["root"]:
        raise HTTPException(403, "root only")
    b = validate(OrgIn, await body(request))
    with Tx() as c:
        cur = c.execute("INSERT INTO orgs(name) VALUES(?)", (b.name,))
        return {"id": cur.lastrowid, "name": b.name}


def validate(model, raw):
    try:
        return model.model_validate(raw)
    except Exception as exc:  # pydantic.ValidationError
        raise HTTPException(422, str(exc)[:300])


def org_or_404(c, org_id):
    o = c.execute("SELECT * FROM orgs WHERE id=?", (org_id,)).fetchone()
    if not o:
        raise HTTPException(404, "organization not found")
    return o


@app.get("/orgs/{org_id}")
def get_org(org_id: int, authorization: Optional[str] = Header(default=None)):
    p = principal(authorization)
    c = conn()
    o = org_or_404(c, org_id)
    member(p, org_id)
    return {"id": o["id"], "name": o["name"]}


@app.post("/orgs/{org_id}/users", status_code=201)
async def create_user(org_id: int, request: Request, authorization: Optional[str] = Header(default=None)):
    p = principal(authorization)
    c = conn()
    org_or_404(c, org_id)
    member(p, org_id, owner=True)
    b = validate(UserIn, await body(request))
    with Tx() as c:
        if c.execute("SELECT 1 FROM users WHERE email=?", (b.email,)).fetchone():
            raise HTTPException(409, "email in use")
        cur = c.execute("INSERT INTO users(org_id,email,pw,role) VALUES(?,?,?,?)", (org_id, b.email, hash_pw(b.password), b.role))
        return {"id": cur.lastrowid, "org_id": org_id, "email": b.email, "role": b.role}


async def body(request):
    try:
        return await request.json()
    except Exception:
        raise HTTPException(422, "invalid JSON")


@app.post("/orgs/{org_id}/events", status_code=201)
async def create_event(org_id: int, request: Request, authorization: Optional[str] = Header(default=None)):
    p = principal(authorization)
    c = conn()
    org_or_404(c, org_id)
    member(p, org_id)
    b = validate(EventIn, await body(request))
    with Tx() as c:
        cur = c.execute("INSERT INTO events(org_id,name,starts_at,venue) VALUES(?,?,?,?)", (org_id, b.name, b.starts_at.timestamp(), b.venue))
        return event_out(c.execute("SELECT * FROM events WHERE id=?", (cur.lastrowid,)).fetchone())


@app.get("/orgs/{org_id}/events")
def list_events(org_id: int, response: Response, limit: int = LIMIT, offset: int = OFFSET):
    c = conn()
    org_or_404(c, org_id)
    rows = [event_out(e) for e in c.execute("SELECT * FROM events WHERE org_id=? ORDER BY starts_at, id", (org_id,))]
    return page(rows, limit, offset, response)


@app.get("/events/{event_id}")
def get_event(event_id: int):
    with Tx() as c:
        e = event_or_404(c, event_id)
        sweep(c, event_id)
        out = event_out(e)
        out["ticket_types"] = [tt_out(c, t) for t in c.execute("SELECT * FROM ttypes WHERE event_id=? ORDER BY id", (event_id,)).fetchall()]
        return out


@app.post("/events/{event_id}/ticket-types", status_code=201)
async def create_tt(event_id: int, request: Request, authorization: Optional[str] = Header(default=None)):
    p = principal(authorization)
    c = conn()
    e = event_or_404(c, event_id)
    member(p, e["org_id"])
    b = validate(TTypeIn, await body(request))
    with Tx() as c:
        cur = c.execute("INSERT INTO ttypes(event_id,name,price,quota) VALUES(?,?,?,?)", (event_id, b.name, b.price_cents, b.quota))
        return tt_out(c, c.execute("SELECT * FROM ttypes WHERE id=?", (cur.lastrowid,)).fetchone())


# ---- version 2: orders -----------------------------------------------------------------

if STAGE >= 2:
    @app.post("/events/{event_id}/orders", status_code=201)
    async def create_order(event_id: int, request: Request, idempotency_key: Optional[str] = Header(default=None)):
        if not idempotency_key or len(idempotency_key) > 100:
            raise HTTPException(422, "Idempotency-Key required")
        b = validate(OrderIn, await body(request))
        key = f"{event_id}:{idempotency_key}" if STAGE >= 5 else idempotency_key
        fingerprint = json.dumps([event_id, b.email, sorted((i.ticket_type_id, i.quantity) for i in b.items)])
        with Tx() as c:
            e = event_or_404(c, event_id)
            old = c.execute("SELECT * FROM orders WHERE idem=?", (key,)).fetchone()
            if old:
                if old["idem_hash"] != fingerprint:
                    raise HTTPException(409, "idempotency key reused with a different request")
                sweep(c, old["event_id"])
                return JSONResponse(order_out(c, order_or_404(c, old["id"])), status_code=200)
            sweep(c, event_id)
            if e["starts_at"] <= now():
                raise HTTPException(409, "event already started")
            types = {}
            for i in b.items:
                tt = c.execute("SELECT * FROM ttypes WHERE id=? AND event_id=?", (i.ticket_type_id, event_id)).fetchone()
                if not tt:
                    raise HTTPException(422, "ticket type not in this event")
                types[tt["id"]] = tt
            for i in b.items:
                tt = types[i.ticket_type_id]
                if STAGE >= 3 and waiting(c, tt["id"]) and not in_final_window(e):
                    raise HTTPException(409, "waiting list first")
                if i.quantity > available(c, tt):
                    raise HTTPException(409, "not enough seats")
            t = now()
            total = sum(i.quantity * types[i.ticket_type_id]["price"] for i in b.items)
            cur = c.execute("INSERT INTO orders(event_id,email,status,total,expires,created,idem,idem_hash) VALUES(?,?,?,?,?,?,?,?)",
                            (event_id, b.email, "pending", total, t + HOLD, t, key, fingerprint))
            for i in b.items:
                c.execute("INSERT INTO items VALUES(?,?,?,?)", (cur.lastrowid, i.ticket_type_id, i.quantity, types[i.ticket_type_id]["price"]))
            audit(c, cur.lastrowid, "created")
            return order_out(c, order_or_404(c, cur.lastrowid))

    def buyer_or_member(c, o, email, authorization):
        e = event_or_404(c, o["event_id"])
        if authorization is not None and (STAGE >= 5 or authorization.startswith("Bearer ")):
            try:
                p = principal(authorization)
                member(p, e["org_id"])
                return
            except HTTPException as exc:
                if STAGE >= 5:
                    raise exc
        if not email or email.lower() != o["email"]:
            raise HTTPException(404, "order not found")

    @app.get("/orders/{order_id}")
    def get_order(order_id: int, email: Optional[str] = None, authorization: Optional[str] = Header(default=None)):
        if STAGE >= 5 and authorization is not None:
            principal(authorization)  # 401 before anything else
        with Tx() as c:
            o = order_or_404(c, order_id)
            sweep(c, o["event_id"])
            o = order_or_404(c, order_id)
            buyer_or_member(c, o, email, authorization)
            return order_out(c, o)

    @app.post("/orders/{order_id}/pay")
    async def pay(order_id: int, request: Request):
        b = validate(PayIn, await body(request))
        with Tx() as c:
            o = order_or_404(c, order_id)
            sweep(c, o["event_id"])
            o = order_or_404(c, order_id)
            if b.email.lower() != o["email"]:
                raise HTTPException(404, "order not found")
            if o["status"] != "pending":
                raise HTTPException(409, "order is not pending")
            if b.payment_token.startswith("fail"):
                return JSONResponse({"detail": "payment declined"}, status_code=402)
            if not b.payment_token.startswith("ok"):
                raise HTTPException(422, "invalid payment token")
            c.execute("UPDATE orders SET status='paid', expires=NULL WHERE id=?", (order_id,))
            audit(c, order_id, "paid")
            return order_out(c, order_or_404(c, order_id))

    @app.post("/orders/{order_id}/cancel")
    async def cancel(order_id: int, request: Request):
        b = validate(EmailIn, await body(request))
        with Tx() as c:
            o = order_or_404(c, order_id)
            sweep(c, o["event_id"])
            o = order_or_404(c, order_id)
            if b.email.lower() != o["email"]:
                raise HTTPException(404, "order not found")
            if o["status"] == "pending":
                c.execute("UPDATE orders SET status='cancelled', expires=NULL WHERE id=?", (order_id,))
                audit(c, order_id, "cancelled")
                promote(c, o["event_id"])
            elif o["status"] == "paid" and STAGE >= 5:
                refundable(c, o)
            else:
                raise HTTPException(409, "cannot cancel")
            return order_out(c, order_or_404(c, order_id))

    @app.get("/events/{event_id}/orders")
    def list_orders(event_id: int, response: Response, status: Optional[str] = None, limit: int = LIMIT, offset: int = OFFSET,
                    authorization: Optional[str] = Header(default=None)):
        p = principal(authorization)
        with Tx() as c:
            e = event_or_404(c, event_id)
            member(p, e["org_id"])
            sweep(c, event_id)
            rows = [order_out(c, o) for o in c.execute("SELECT * FROM orders WHERE event_id=? ORDER BY id", (event_id,)).fetchall()
                    if not status or o["status"] == status]
            return page(rows, limit, offset, response)


# ---- version 3: refunds, waiting list, audit ----------------------------------------------

def tt_or_404(c, tt_id):
    t = c.execute("SELECT * FROM ttypes WHERE id=?", (tt_id,)).fetchone()
    if not t:
        raise HTTPException(404, "ticket type not found")
    return t


if STAGE >= 3:
    @app.post("/orders/{order_id}/refund")
    def refund(order_id: int, authorization: Optional[str] = Header(default=None)):
        p = principal(authorization)
        with Tx() as c:
            o = order_or_404(c, order_id)
            e = event_or_404(c, o["event_id"])
            member(p, e["org_id"], owner=STAGE >= 4)
            sweep(c, o["event_id"])
            refundable(c, order_or_404(c, order_id))
            return order_out(c, order_or_404(c, order_id))

    def entry_out(c, w):
        position = c.execute("SELECT COUNT(*) FROM waitlist WHERE tt_id=? AND status='waiting' AND id<=?", (w["tt_id"], w["id"])).fetchone()[0]
        return {"id": w["id"], "ticket_type_id": w["tt_id"], "email": w["email"], "quantity": w["qty"],
                "position": position if w["status"] == "waiting" else None, "status": w["status"]}

    @app.post("/ticket-types/{tt_id}/waitlist", status_code=201)
    async def join_waitlist(tt_id: int, request: Request):
        b = validate(WaitIn, await body(request))
        with Tx() as c:
            tt = tt_or_404(c, tt_id)
            sweep(c, tt["event_id"])
            if available(c, tt) >= b.quantity:
                raise HTTPException(409, "seats available: order instead")
            if c.execute("SELECT 1 FROM waitlist WHERE tt_id=? AND email=? AND status='waiting'", (tt_id, b.email)).fetchone():
                raise HTTPException(409, "already waiting")
            cur = c.execute("INSERT INTO waitlist(tt_id,email,qty,status) VALUES(?,?,?,'waiting')", (tt_id, b.email, b.quantity))
            return entry_out(c, c.execute("SELECT * FROM waitlist WHERE id=?", (cur.lastrowid,)).fetchone())

    @app.get("/ticket-types/{tt_id}/waitlist")
    def list_waitlist(tt_id: int, response: Response, limit: int = LIMIT, offset: int = OFFSET,
                      authorization: Optional[str] = Header(default=None)):
        p = principal(authorization)
        with Tx() as c:
            tt = tt_or_404(c, tt_id)
            member(p, event_or_404(c, tt["event_id"])["org_id"])
            sweep(c, tt["event_id"])
            return page([entry_out(c, w) for w in waiting(c, tt_id)], limit, offset, response)

    @app.get("/orgs/{org_id}/audit")
    def list_audit(org_id: int, response: Response, limit: int = LIMIT, offset: int = OFFSET,
                   authorization: Optional[str] = Header(default=None)):
        p = principal(authorization)
        with Tx() as c:
            org_or_404(c, org_id)
            member(p, org_id, owner=True)
            for e in c.execute("SELECT id FROM events WHERE org_id=?", (org_id,)).fetchall():
                sweep(c, e["id"])
            rows = [{"id": a["id"], "order_id": a["order_id"], "action": a["action"], "at": iso(a["at"])}
                    for a in c.execute("SELECT * FROM audit WHERE org_id=? ORDER BY id", (org_id,))]
            return page(rows, limit, offset, response)


# ---- version 4: report -----------------------------------------------------------------------

if STAGE >= 4:
    @app.get("/events/{event_id}/report")
    def report(event_id: int, authorization: Optional[str] = Header(default=None)):
        p = principal(authorization)
        with Tx() as c:
            e = event_or_404(c, event_id)
            member(p, e["org_id"])
            sweep(c, event_id)
            out = []
            for tt in c.execute("SELECT * FROM ttypes WHERE event_id=? ORDER BY id", (event_id,)).fetchall():
                def seats(where, *args):
                    return c.execute("SELECT COALESCE(SUM(i.qty),0), COALESCE(SUM(i.qty*i.price),0) FROM items i JOIN orders o ON o.id=i.order_id "
                                     "WHERE i.tt_id=? AND " + where, (tt["id"], *args)).fetchone()
                sold, revenue = seats("o.status='paid'")
                refunded, _ = seats("o.status='refunded'")
                pending, _ = seats("o.status='pending' AND o.expires>?", now())
                wait = c.execute("SELECT COALESCE(SUM(qty),0) FROM waitlist WHERE tt_id=? AND status='waiting'", (tt["id"],)).fetchone()[0]
                out.append({"ticket_type_id": tt["id"], "sold": sold, "refunded": refunded, "pending": pending,
                            "available": available(c, tt), "waiting": wait, "revenue_cents": revenue})
            return {"event_id": event_id, "ticket_types": out}
