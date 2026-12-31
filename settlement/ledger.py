"""Offline accounting exercise with invented merchants and a synthetic event format.

No API calls, real keys, payer identifiers or HTTP handlers. Provider-specific
verification and daily bank/credit reconciliation are required before real use.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

MERCHANTS = {"kopi": "example-food", "bunga": "example-vet"}
AMOUNTS = (1000, 2000, 3500, 5000)      # All amounts in Malaysian sen
FEE = 125 + 10                          # FPX Basic estimate including SST allowance
PER_ACTOR, GLOBAL = 8, 120              # New sessions per rolling minute
TOKEN = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
FIELDS = frozenset(("id", "bill", "payment", "merchant", "currency", "amount", "action"))


class Conflict(ValueError):
    """The proposed action disagrees with a stored order, key, or event."""


class Busy(ValueError):
    """No new checkouts. Verified payment events must still be reconciled."""


def identifier(value):
    if type(value) is not str or TOKEN.fullmatch(value) is None:
        raise ValueError("invalid identifier")
    return value


@dataclass(frozen=True)
class Bill:
    id: str
    merchant: str
    amount: int
    state: str


@dataclass(frozen=True)
class Totals:
    paid: int
    gross: int
    fees: int
    refunds: int
    held: int

    @property
    def net(self):
        return self.gross - self.fees - self.refunds


SCHEMA = """
CREATE TABLE IF NOT EXISTS bills(
    id TEXT PRIMARY KEY, actor TEXT NOT NULL, request TEXT NOT NULL,
    merchant TEXT NOT NULL, amount INTEGER NOT NULL, opened INTEGER NOT NULL,
    payment TEXT UNIQUE, paid INTEGER NOT NULL DEFAULT 0, reversed INTEGER NOT NULL DEFAULT 0,
    UNIQUE (actor, request)
);
CREATE INDEX IF NOT EXISTS bill_actor_time ON bills(actor, opened);
CREATE INDEX IF NOT EXISTS bill_time ON bills(opened);
CREATE TABLE IF NOT EXISTS events(
    id TEXT PRIMARY KEY, bill TEXT NOT NULL REFERENCES bills(id),
    action TEXT NOT NULL, digest TEXT NOT NULL, received INTEGER NOT NULL
);
"""


def bill(row):
    state = ("refunded" if row["paid"] else "hold") if row["reversed"] else (
        "paid" if row["paid"] else "pending")
    return Bill(row["id"], row["merchant"], row["amount"], state)


class Ledger:
    """One SQLite file, one connection per transaction, no in-memory totals."""

    def __init__(self, path: Path, demo_secret: bytes, now: Callable = time.time):
        if type(demo_secret) is not bytes or len(demo_secret) < 32:
            raise ValueError("create a fresh test key with secrets.token_bytes(32)")
        self.path, self._secret, self.now = path, demo_secret, now
        with self.db() as cx:
            cx.executescript(SCHEMA)

    @contextmanager
    def db(self):
        cx = sqlite3.connect(self.path, timeout=10)
        try:
            cx.row_factory = sqlite3.Row
            cx.execute("PRAGMA foreign_keys = ON")
            with cx:
                yield cx
        finally:
            cx.close()

    def open(self, actor: str, request: str, cause: str, amount: int) -> Bill:
        # The server supplies a short-lived pseudonymous actor. A browser
        # can request an amount and cause but cannot supply a merchant or fee.
        identifier(actor)
        identifier(request)
        if type(amount) is not int or amount not in AMOUNTS or identifier(cause) not in MERCHANTS:
            raise ValueError("unsupported choice")
        merchant = MERCHANTS[cause]
        with self.db() as cx:
            cx.execute("BEGIN IMMEDIATE")
            prior = cx.execute("SELECT * FROM bills WHERE actor=? AND request=?", (actor, request)).fetchone()
            if prior:
                if (prior["amount"], prior["merchant"]) != (amount, merchant):
                    raise Conflict("request reused with changed terms")
                return bill(prior)
            now = int(self.now())
            user = cx.execute("SELECT count(*) FROM bills WHERE actor=? AND opened>?", (actor, now-60)).fetchone()[0]
            total = cx.execute("SELECT count(*) FROM bills WHERE opened>?", (now-60,)).fetchone()[0]
            if user >= PER_ACTOR or total >= GLOBAL:
                raise Busy("checkout limit")
            token = "demo_" + secrets.token_urlsafe(18)
            cx.execute("INSERT INTO bills(id,actor,request,merchant,amount,opened) VALUES (?,?,?,?,?,?)",
                       (token, actor, request, merchant, amount, now))
            return Bill(token, merchant, amount, "pending")

    def verify(self, body: bytes, signature: str) -> dict:
        # The local simulator signs canonical JSON. This format is deliberately
        # independent of any vendor and must never be used for vendor callbacks.
        if type(body) is not bytes or not 1 <= len(body) <= 1024:
            raise ValueError("invalid payload size")
        expected = hmac.new(self._secret, body, "sha256").hexdigest()
        if type(signature) is not str or not signature.isascii() or not hmac.compare_digest(expected, signature):
            raise ValueError("unauthenticated event")
        e = json.loads(body.decode("ascii"))
        if (type(e) is not dict or set(e) != FIELDS or type(e["amount"]) is not int or
                json.dumps(e, sort_keys=True, separators=(",", ":")).encode("ascii") != body):
            raise ValueError("invalid event schema")
        for key in FIELDS - {"amount"}:
            identifier(e[key])
        if e["currency"] != "MYR" or e["action"] not in ("paid", "refunded"):
            raise ValueError("unsupported event")
        return e

    def apply(self, body: bytes, signature: str) -> Bill:
        e = self.verify(body, signature)
        digest = hashlib.sha256(body).hexdigest()
        with self.db() as cx:
            cx.execute("BEGIN IMMEDIATE")
            row = cx.execute("SELECT * FROM bills WHERE id=?", (e["bill"],)).fetchone()
            if not row or (row["merchant"], row["amount"]) != (e["merchant"], e["amount"]):
                raise Conflict("bill mismatch")
            prior = cx.execute("SELECT digest FROM events WHERE id=?", (e["id"],)).fetchone()
            if prior:
                if prior["digest"] != digest:
                    raise Conflict("event ID reused")
                return bill(row)
            if row["payment"] and row["payment"] != e["payment"]:
                raise Conflict("another payment for the same bill requires review")
            # A reversal may arrive first. Hold it and record zero income
            # until payment arrives. Never reinstate a reversed entitlement.
            try:
                cx.execute("""UPDATE bills SET payment=?,
                    paid=max(paid,?), reversed=max(reversed,?) WHERE id=?""",
                    (e["payment"], int(e["action"]=="paid"), int(e["action"]=="refunded"), e["bill"]))
            except sqlite3.IntegrityError as exc:
                raise Conflict("payment allocated to another bill") from exc
            cx.execute("INSERT INTO events VALUES(?,?,?,?,?)",
                       (e["id"], e["bill"], e["action"], digest, int(self.now())))
            return bill(cx.execute("SELECT * FROM bills WHERE id=?", (e["bill"],)).fetchone())

    def totals(self, cause=None) -> Totals:
        clause, args = ("", ()) if cause is None else (" WHERE merchant=?", (MERCHANTS[identifier(cause)],))
        with self.db() as cx:
            values = cx.execute("""SELECT sum(paid*(1-reversed)), sum(amount*paid),
                sum(paid*?), sum(amount*paid*reversed), sum((1-paid)*reversed)
                FROM bills""" + clause, (FEE, *args)).fetchone()
            return Totals(*(int(x or 0) for x in values))
