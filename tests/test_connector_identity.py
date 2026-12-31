from types import SimpleNamespace

from vedic_mcp import oauth


def _req(token):
    return SimpleNamespace(headers={"authorization": f"Bearer {token}"} if token else {})


def test_signed_access_token_identifies_the_caller(monkeypatch):
    monkeypatch.setenv("ORCID_CLIENT_SECRET", "test-only")
    good = "vat_" + oauth.seal("access", {"o": "github:123", "aud": oauth.resource()}, 60)
    wrong_aud = "vat_" + oauth.seal("access", {"o": "github:123", "aud": "https://elsewhere/mcp"}, 60)
    wrong_kind = "vat_" + oauth.seal("ident", {"o": "github:123", "aud": oauth.resource()}, 60)
    assert oauth.identity_from_request(_req(good)) == "github:123"
    for bad in (wrong_aud, wrong_kind, good + "x", "vat_junk", "", None):
        assert oauth.identity_from_request(_req(bad)) is None
