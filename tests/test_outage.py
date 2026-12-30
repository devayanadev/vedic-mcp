"""What still works when the database stops answering. Every test cuts it on purpose."""
import asyncio
import json
import time
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from vedic_mcp import account, oauth, storage

WHO = "github:123"
ROW = {"orcid": WHO, "birth_iso": "2000-01-01T06:30:00+05:30", "latitude": 28.6, "longitude": 77.2}


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://db.test")
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "k")
    monkeypatch.setattr(storage, "_down_until", 0.0)
    storage._profiles.clear()
    yield
    storage._profiles.clear()


def cut(monkeypatch):
    calls = []

    def dead(*a, **k):
        calls.append(a)
        raise httpx.ConnectTimeout("cut")
    monkeypatch.setattr(httpx, "request", dead)
    return calls


def test_second_call_fails_at_once_without_touching_the_network(monkeypatch):
    calls = cut(monkeypatch)
    for _ in range(3):
        with pytest.raises(storage.StorageDown):
            storage.get_profile(WHO)
    assert len(calls) == 1


def test_recovers_after_the_cooldown(monkeypatch):
    monkeypatch.setattr(storage, "_down_until", time.monotonic() - 1)
    monkeypatch.setattr(httpx, "request", lambda *a, **k: httpx.Response(200, json=[ROW]))
    assert storage.get_profile(WHO)["birth_iso"] == ROW["birth_iso"]


def test_known_user_keeps_reading_and_a_stranger_gets_the_truth(monkeypatch):
    monkeypatch.setattr(account, "_who", lambda *a: WHO)
    storage._remember(WHO, ROW)
    cut(monkeypatch)
    assert account.resolve_birth()[0] == ROW["birth_iso"]
    storage._profiles.clear()
    with pytest.raises(RuntimeError, match="nothing is lost"):
        account.resolve_birth()


def test_forget_me_also_clears_the_memory_copy(monkeypatch):
    storage._remember(WHO, ROW)
    monkeypatch.setattr(storage, "_req", lambda *a, **k: [])
    storage.delete_user(WHO)
    assert WHO not in storage._profiles


class Req:
    def __init__(self, token):
        self.cid = oauth.seal("client", {"r": []})
        self.b = f"grant_type=refresh_token&client_id={self.cid}&refresh_token={token}".encode()

    async def body(self):
        return self.b


def refresh(monkeypatch, fail_on=None, gone=False):
    """Run one refresh against a fake table, cutting the database at the named step. Returns (status, body, table)."""
    r = Req("old")
    row = {"orcid": WHO, "client_id": oauth._h(r.cid),
           "expires_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()}
    table = {storage.hash_token("old"): row}

    def step(name, fn):
        def run(*a):
            if name == fail_on:
                raise storage.StorageDown("cut")
            return fn(*a)
        monkeypatch.setattr(storage, name, run)
    step("get_refresh", table.get)
    step("add_refresh", lambda h, o, c, e: table.__setitem__(h, {"orcid": o, "client_id": c, "expires_at": e}))
    step("drop_refresh", lambda h: bool(table.pop(h, None)) and not (gone and h == storage.hash_token("old")))
    res = asyncio.run(oauth.token(r))
    return res.status_code, json.loads(res.body), table


def test_refresh_swaps_the_token(monkeypatch):
    code, body, table = refresh(monkeypatch)
    assert code == 200 and list(table) == [storage.hash_token(body["refresh_token"])]


@pytest.mark.parametrize("step", ["get_refresh", "add_refresh"])
def test_a_cut_before_the_swap_keeps_the_old_session(monkeypatch, step):
    code, _, table = refresh(monkeypatch, step)
    assert code == 503 and storage.hash_token("old") in table


def test_a_cut_during_the_swap_still_gives_a_working_session(monkeypatch):
    code, body, table = refresh(monkeypatch, "drop_refresh")
    assert code == 200 and storage.hash_token(body["refresh_token"]) in table


def test_losing_a_race_issues_nothing(monkeypatch):
    code, body, table = refresh(monkeypatch, gone=True)
    assert code == 400 and body["error"] == "invalid_grant" and not table
