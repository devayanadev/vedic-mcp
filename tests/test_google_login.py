"""Google sign-in against a fake Google (no network, no database)."""
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from test_github_login import _connect, client  # noqa: F401  (shared fake app)
from vedic_mcp import account

REAL_CLIENT = httpx.AsyncClient  # taken at import, before any fixture patches it


@pytest.fixture()
def google(client, monkeypatch):  # noqa: F811
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "APP-G")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "g-secret")
    return client


def test_two_providers_show_a_choice_with_logo(google):
    *_, r = _connect(google)
    assert r.status_code == 200 and "class=seal" in r.text
    assert "Sign in with Google" in r.text and "Sign in with GitHub" in r.text
    assert "vedic_oauth=" in r.headers["set-cookie"]


def test_google_identity_uses_the_subject_id(google, monkeypatch):
    def fake(req):
        if req.url.host == "oauth2.googleapis.com":
            assert parse_qs(req.content.decode())["grant_type"] == ["authorization_code"]
            return httpx.Response(200, json={"access_token": "ya29.fake"})
        return httpx.Response(200, json={"sub": "110169484474386276334", "email": "private@example.com"})

    monkeypatch.setattr(account.httpx, "AsyncClient", lambda **kw: REAL_CLIENT(transport=httpx.MockTransport(fake), **kw))
    import asyncio
    ident, bad = asyncio.run(account._identity("google", "c"))
    assert bad is None and ident == ("google:110169484474386276334", "Google account")
    assert account.valid_identity(ident[0])
    url = account.authorize_url("google", "s")
    assert parse_qs(urlparse(url).query)["scope"] == ["openid"]
