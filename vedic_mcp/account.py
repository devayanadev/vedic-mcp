"""account.py - sign in with ORCID, then save your birth details and fetch only what is new.

Flow: /auth/orcid/login -> ORCID -> /auth/orcid/callback -> a private token shown once. AI tools take
that token as an argument. Only a hash of the token is stored; signing in again replaces it.
Everything is lazy and optional: if this module or the database is down, the astrology tools still work.
"""
import hashlib
import hmac
import html
import os
import re
import secrets
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx

from vedic_mcp import core
from vedic_mcp import storage

ORCID_AUTHORIZE = "https://orcid.org/oauth/authorize"
ORCID_TOKEN = "https://orcid.org/oauth/token"
ORCID_RE = re.compile(r"^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$")
GITHUB_AUTHORIZE = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN = "https://github.com/login/oauth/access_token"
GITHUB_USER = "https://api.github.com/user"
GOOGLE_AUTHORIZE = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
GOOGLE_USER = "https://openidconnect.googleapis.com/v1/userinfo"
NAMES = {"google": "Google", "github": "GitHub", "orcid": "ORCID"}
# A user is identified by an ORCID iD, "github:<numeric account id>" or "google:<subject id>" (ids never change).
IDENT_RE = re.compile(r"^(\d{4}-\d{4}-\d{4}-\d{3}[\dX]|github:[1-9]\d{0,19}|google:\d{1,255})$")


def valid_identity(value) -> bool:
    return isinstance(value, str) and bool(IDENT_RE.match(value))


def github_enabled() -> bool:
    return bool(os.environ.get("GITHUB_CLIENT_ID", "").strip() and os.environ.get("GITHUB_CLIENT_SECRET", "").strip())


def google_enabled() -> bool:
    return bool(os.environ.get("GOOGLE_CLIENT_ID", "").strip() and os.environ.get("GOOGLE_CLIENT_SECRET", "").strip())


def providers() -> list[str]:
    """Sign-in choices offered to people, in the order shown."""
    found = [n for n, on in (("google", google_enabled()), ("github", github_enabled())) if on]
    return found or ["orcid"]


def default_provider() -> str:
    """GitHub when it is configured, otherwise ORCID."""
    return "github" if github_enabled() else "orcid"
COOKIE = "vedic_oauth"
STATE_TTL = 600


def base_url() -> str:
    local = os.environ.get("VEDIC_BASE_URL", "").strip().rstrip("/")
    if local:
        return local
    host = os.environ.get("SPACE_HOST", "").strip() or "dev2180-vedic-mcp-space.hf.space"
    return f"https://{host}"


def redirect_uri(provider: str = "orcid") -> str:
    return base_url() + f"/auth/{provider}/callback"


def authorize_url(provider: str, state: str) -> str | None:
    """The provider's sign-in address for this state, or None when that provider is not configured."""
    if provider == "google":
        if not google_enabled():
            return None
        # openid only: Google returns a stable account id, no email address or name
        return GOOGLE_AUTHORIZE + "?" + urlencode({"client_id": os.environ["GOOGLE_CLIENT_ID"].strip(),
                                                   "redirect_uri": redirect_uri("google"), "response_type": "code",
                                                   "scope": "openid", "state": state, "prompt": "select_account"})
    if provider == "github":
        cid = os.environ.get("GITHUB_CLIENT_ID", "").strip()
        if not cid or not github_enabled():
            return None
        # no scope: GitHub then shares only the public profile, which is all we read (the numeric id)
        return GITHUB_AUTHORIZE + "?" + urlencode({"client_id": cid, "redirect_uri": redirect_uri("github"),
                                                    "state": state, "allow_signup": "true"})
    cid = os.environ.get("ORCID_CLIENT_ID", "").strip()
    if not cid:
        return None
    return ORCID_AUTHORIZE + "?" + urlencode({"client_id": cid, "response_type": "code", "scope": "openid",
                                               "redirect_uri": redirect_uri("orcid"), "state": state})


def _secret() -> bytes:
    s = os.environ.get("ORCID_CLIENT_SECRET", "").strip()
    if not s:
        raise RuntimeError("ORCID_CLIENT_SECRET is not set")
    return s.encode()


def _sign(msg: str) -> str:
    return hmac.new(_secret(), msg.encode(), hashlib.sha256).hexdigest()[:32]


def make_state(nonce: str) -> str:
    body = f"{int(time.time())}.{nonce}"
    return f"{body}.{_sign(body)}"


def check_state(state: str, nonce_cookie: str) -> bool:
    try:
        ts, nonce, sig = state.split(".")
        return (hmac.compare_digest(sig, _sign(f"{ts}.{nonce}")) and hmac.compare_digest(nonce, nonce_cookie or "")
                and 0 <= time.time() - int(ts) <= STATE_TTL)
    except (ValueError, RuntimeError):
        return False


# ------------------------------------------------------------------ pages
def _seal_uri() -> str:
    import base64
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "seal.png"), "rb") as f:
            return "data:image/png;base64," + base64.b64encode(f.read()).decode()
    except OSError:
        return ""


def _sky() -> str:
    """Backdrop painted by Chitra, Devayana's theme engine: a lamp on a hill, its light rising as threads."""
    return "<div class=sky aria-hidden=true></div>"


_CSS = """
*{box-sizing:border-box}
html{background:#050406}
body{margin:0;min-height:100vh;min-height:100svh;display:flex;align-items:center;justify-content:center;padding:1.2rem 1.6rem;
overflow-x:hidden;color:#fbeed6;line-height:1.55;font-family:Mukta,system-ui,sans-serif}
.sky{position:fixed;inset:0;z-index:-1;pointer-events:none;background:#050406 url(/chitra-l.webp) 30% 60%/cover no-repeat}
.card{width:100%;max-width:23rem;text-align:center;text-shadow:0 1px 10px #050406,0 0 3px #050406}
.seal img{display:block;width:58px;height:58px;margin:0 auto .2rem;object-fit:cover;opacity:.9;
-webkit-mask-image:radial-gradient(circle,#000 45%,transparent 72%);mask-image:radial-gradient(circle,#000 45%,transparent 72%)}
.brand{color:#e8a96a;font-size:.95rem}
.brand i{display:none}
h2{font:400 2.1rem/1.15 Yatra,Georgia,serif;margin:.15rem 0 .5rem;text-wrap:balance;color:#fbeed6}
p{margin:.5rem 0;color:#e6d6c0}
a{color:#f3b36f}
button,.btn{flex:1;display:block;width:100%;font:400 1.25rem/1.4 Yatra,Georgia,serif;color:#fbeed6;cursor:pointer;
text-align:center;text-decoration:none;background:transparent;border:0;padding:.8rem 1rem .9rem;position:relative;text-shadow:inherit}
button:after,.btn:after{content:"";position:absolute;left:8%;right:8%;bottom:.3rem;height:1px;
background:linear-gradient(90deg,transparent,#c9855266,transparent)}
.primary{color:#ffe3b0}
.primary:after{left:0;right:0;height:2px;background:linear-gradient(90deg,transparent,#e2571c,#fff1d6,#e2571c,transparent);
box-shadow:0 0 14px #e2571caa}
button:hover,.btn:hover,button:focus-visible,.btn:focus-visible{background:radial-gradient(60% 80% at 50% 60%,#e2571c33,transparent)}
button:active,.btn:active{transform:scale(.98)}
.btns{display:flex;gap:.7rem}
.who{color:#c9a98c;font-size:.85rem;margin:.3rem 0}
.chip{display:block;color:#ffe3b0;font-size:1.1rem;margin:0 0 .8rem}
.perm{list-style:none;padding:0;margin:.4rem 0 .9rem}
.perm li{padding:.25rem 0;color:#f0e2cc}
.fine{color:#b7a08a;font-size:.82rem;margin:.9rem 0 0}
code{background:#140b0c;border-radius:6px;padding:.05rem .4rem;font-size:.88em;color:#ffe3b0}
.token{background:#0d0809e6;border:1px dashed #c9855288;border-radius:12px;padding:.9rem;user-select:all;
font:.82rem ui-monospace,Menlo,Consolas,monospace;color:#ffe3b0;word-break:break-all;white-space:pre-wrap;text-align:left}
.warn{margin-top:.9rem;color:#f6c98a;font-size:.9rem}
.card.wide{max-width:46rem;text-align:left;background:#050406e6;box-shadow:0 0 60px 40px #050406e6;margin:2rem 0}
.card.wide h2{font-size:1.8rem}.card.wide h3{margin:1.4rem 0 .4rem;font:400 1.2rem Yatra,Georgia,serif;color:#ffe3b0}
.tools{list-style:none;padding:0;margin:.4rem 0}.tools li{padding:.45rem 0;border-top:1px solid #c9855233;font-size:.93rem}
.tools code{margin-right:.4rem}.tools .w{color:#f6c98a;font-size:.8rem;margin-left:.4rem}
details>summary{cursor:pointer;color:#f3b36f;margin:.4rem 0}
@media (orientation:portrait){.sky{background-image:url(/chitra-p.webp);background-size:auto 100%;background-position:50% -12vh}
body{align-items:flex-end}}
@media (orientation:landscape) and (min-width:860px){body{justify-content:flex-end;padding-right:8vw}}
"""
_PAGE = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
         "<title>Vedic MCP</title><link rel=icon href=/icon.png><link rel=apple-touch-icon href=/icon.png><link rel=stylesheet href=/chitra-fonts.css><style>" + _CSS + "</style><body>" + _sky() + "<main class='card has-seal'>"
         "<div class=seal><img alt='' src='" + _seal_uri() + "'></div>"
         "<div class=brand><i>&#9788;</i><span>Vedic MCP</span></div>@@CONTENT@@"
         "<p class=fine><a href='/help'>Help</a> &middot; <a href='/privacy'>Privacy</a> &middot; <a href='/terms'>Terms</a> &middot; <a href='/support'>Support</a></p>"
         "</main></body>")


def _page(inner: str, status: int = 200, wide: bool = False):
    from starlette.responses import HTMLResponse
    page = _PAGE.replace("<main class='card has-seal'>", "<main class='card has-seal wide'>") if wide else _PAGE
    return HTMLResponse(page.replace("@@CONTENT@@", inner), status_code=status,
                        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


async def _login(provider: str):
    from starlette.responses import RedirectResponse
    name = NAMES[provider]
    try:
        nonce = secrets.token_urlsafe(16)
        state = make_state(nonce)
    except RuntimeError as exc:
        return _page(f"<h2>Sign-in unavailable</h2><p>{html.escape(str(exc))}</p>", 503)
    url = authorize_url(provider, state)
    if not url:
        return _page(f"<h2>Sign-in unavailable</h2><p>{name} sign-in is not set up on this Space.</p>", 503)
    resp = RedirectResponse(url, status_code=302)
    resp.set_cookie(COOKIE, nonce, max_age=STATE_TTL, httponly=True, secure=True, samesite="lax")
    return resp


async def login(request):
    return await _login("orcid")


async def github_login(request):
    return await _login("github")


async def _github_identity(code: str):
    """Trade a GitHub code for the account's numeric id. Returns ((identity, label), None) or (None, error_response)."""
    try:
        async with httpx.AsyncClient(timeout=20) as c:
            r = await c.post(GITHUB_TOKEN, headers={"Accept": "application/json"}, data={
                "client_id": os.environ.get("GITHUB_CLIENT_ID", "").strip(),
                "client_secret": os.environ.get("GITHUB_CLIENT_SECRET", "").strip(),
                "code": code, "redirect_uri": redirect_uri("github")})
            body = r.json() if r.status_code == 200 else {}
            access = body.get("access_token")
            if not access:  # GitHub answers 200 with an error field for a bad code or secret
                why = str(body.get("error", f"HTTP {r.status_code}"))[:60]
                return None, _page(f"<h2>Sign-in failed</h2><p>GitHub refused the code ({html.escape(why)}).</p>"
                                   "<p>Start the sign-in again.</p>", 502)
            u = await c.get(GITHUB_USER, headers={"Authorization": f"Bearer {access}", "Accept": "application/vnd.github+json",
                                                  "User-Agent": "vedic-mcp"})
            info = u.json() if u.status_code == 200 else {}
    except Exception as exc:  # noqa: BLE001
        return None, _page(f"<h2>Sign-in failed</h2><p>Could not reach GitHub ({type(exc).__name__}).</p>", 502)
    uid = info.get("id")
    if not isinstance(uid, int) or isinstance(uid, bool) or uid < 1:
        return None, _page("<h2>Sign-in failed</h2><p>GitHub did not return an account id.</p>", 502)
    login_name = re.sub(r"[^A-Za-z0-9-]", "", str(info.get("login", "")))[:39]
    return (f"github:{uid}", login_name or f"id {uid}"), None


async def google_login(request):
    return await _login("google")


async def _google_identity(code: str):
    """Trade a Google code for the account's subject id. Returns ((identity, label), None) or (None, error_response)."""
    try:
        async with httpx.AsyncClient(timeout=20) as c:
            r = await c.post(GOOGLE_TOKEN, data={
                "client_id": os.environ.get("GOOGLE_CLIENT_ID", "").strip(),
                "client_secret": os.environ.get("GOOGLE_CLIENT_SECRET", "").strip(),
                "grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri("google")})
            access = r.json().get("access_token") if r.status_code == 200 else None
            if not access:
                return None, _page(f"<h2>Sign-in failed</h2><p>Google refused the code (HTTP {r.status_code}).</p>"
                                   "<p>Start the sign-in again.</p>", 502)
            u = await c.get(GOOGLE_USER, headers={"Authorization": f"Bearer {access}"})
            info = u.json() if u.status_code == 200 else {}
    except Exception as exc:  # noqa: BLE001
        return None, _page(f"<h2>Sign-in failed</h2><p>Could not reach Google ({type(exc).__name__}).</p>", 502)
    uid = str(info.get("sub", ""))
    if not re.fullmatch(r"\d{1,255}", uid):
        return None, _page("<h2>Sign-in failed</h2><p>Google did not return an account id.</p>", 502)
    return (f"google:{uid}", "Google account"), None


async def _exchange(code: str):
    """Trade an ORCID code for the user's iD. Returns (orcid, None) or (None, error_response)."""
    try:
        async with httpx.AsyncClient(timeout=20) as c:
            r = await c.post(ORCID_TOKEN, headers={"Accept": "application/json"}, data={
                "client_id": os.environ.get("ORCID_CLIENT_ID", "").strip(),
                "client_secret": os.environ.get("ORCID_CLIENT_SECRET", "").strip(),
                "grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri()})
        if r.status_code != 200:
            try:
                body = r.json()
                why = f"{body.get('error', '')}: {body.get('error_description', '')}"[:160]
            except ValueError:
                why = ""
            hint = ""
            if r.status_code in (400, 401) and "invalid_client" in why or r.status_code == 401:
                hint = ("<p>ORCID did not accept this app's client ID and secret. Re-check the "
                        "<code>ORCID_CLIENT_SECRET</code> Space secret against ORCID Developer Tools.</p>")
            return None, _page(f"<h2>Sign-in failed</h2><p>ORCID refused the code (HTTP {r.status_code}"
                               f"{': ' + html.escape(why) if why.strip(': ') else ''}).</p>{hint}"
                               "<p>Start the sign-in again.</p>", 502)
        orcid = str(r.json().get("orcid", ""))
    except Exception as exc:  # noqa: BLE001
        return None, _page(f"<h2>Sign-in failed</h2><p>Could not reach ORCID ({type(exc).__name__}).</p>", 502)
    if not ORCID_RE.match(orcid):
        return None, _page("<h2>Sign-in failed</h2><p>ORCID did not return an iD.</p>", 502)
    return orcid, None


async def _callback(request, provider: str):
    q = request.query_params
    state = q.get("state", "")
    if state.startswith("oauth."):  # a connector (Claude/ChatGPT) sign-in, handled in oauth.py
        from vedic_mcp import oauth
        pend = oauth.open_pending(state, request.cookies.get(COOKIE, ""))
        if not pend:
            return _page("<h2>Sign-in failed</h2><p>The sign-in expired or did not match this browser. "
                         "Start again from the connector.</p>", 400)
        if q.get("error") or not q.get("code"):
            return oauth._redirect(pend["ru"], {"error": "access_denied", "state": pend["st"], "iss": oauth.base()}, True)
        ident, bad = await _identity(provider, q["code"])
        return bad or oauth.consent_page(ident[0], pend, ident[1])
    if q.get("error"):
        return _page(f"<h2>Sign-in cancelled</h2><p>The provider said: {html.escape(q.get('error', '')[:80])}.</p>", 400)
    code = q.get("code", "")
    try:
        ok = bool(code) and check_state(state, request.cookies.get(COOKIE, ""))
    except Exception:  # noqa: BLE001
        ok = False
    if not ok:
        return _page("<h2>Sign-in failed</h2><p>The sign-in link expired or did not match this browser. "
                     f"<a href='/auth/{provider}/login'>Try again</a>.</p>", 400)
    ident, bad = await _identity(provider, code)
    if bad:
        return bad
    orcid, label = ident
    token = "vmcp_" + secrets.token_urlsafe(32)
    try:
        storage.set_user_token(orcid, token)
    except Exception as exc:  # noqa: BLE001
        return _page(f"<h2>Signed in, but saving failed</h2><p>{html.escape(str(exc))}</p>", 502)
    resp = _page(
        f"<h2>Signed in</h2><div class=chip>{html.escape(label)}</div>"
        "<p>Your private token. It is shown once, and signing in again replaces it:</p>"
        f"<div class=token>{html.escape(token)}</div>"
        "<p class=fine style='text-align:left'>Only needed for clients that cannot sign in themselves. "
        "Paste it as the <code>token</code> argument of <code>my_updates</code> or <code>save_profile</code>.</p>"
        "<div class=warn>Anyone with this token can read your saved data. Do not share it.</div>")
    resp.delete_cookie(COOKIE)
    return resp


async def _identity(provider: str, code: str):
    """(identity, label) for a provider's code, or (None, error_response)."""
    if provider == "google":
        return await _google_identity(code)
    if provider == "github":
        return await _github_identity(code)
    orcid, bad = await _exchange(code)
    return ((orcid, orcid), None) if not bad else (None, bad)


async def callback(request):
    return await _callback(request, "orcid")


async def github_callback(request):
    return await _callback(request, "github")


async def google_callback(request):
    return await _callback(request, "google")


def buttons(links: list[tuple[str, str]]) -> str:
    """One button per sign-in choice; the first is the highlighted one."""
    return "".join(f"<p><a class='btn{' primary' if i == 0 else ''}' href='{html.escape(url)}'>"
                   f"Sign in with {NAMES[name]}</a></p>" for i, (name, url) in enumerate(links))


async def landing(request):
    return _page("<h2>Your Vedic MCP account</h2><p>Sign in to save your birth details and "
                 f"use them from Claude, ChatGPT or any MCP client.</p>"
                 + buttons([(n, f"/auth/{n}/login") for n in providers() + ([] if "orcid" in providers() else ["orcid"])]) +
                 "<p class=fine>To connect Claude or ChatGPT, add the connector URL and sign in there instead.</p>")


async def painting(request):
    from starlette.responses import Response
    name = "chitra-p.webp" if request.url.path.endswith("-p.webp") else "chitra-l.webp"
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), "rb") as f:
            data = f.read()
    except OSError:
        return Response(status_code=404)
    return Response(data, media_type="image/webp", headers={"Cache-Control": "public, max-age=86400"})


async def fonts(request):
    from starlette.responses import Response
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "chitra-fonts.css"), "rb") as f:
        return Response(f.read(), media_type="text/css", headers={"Cache-Control": "public, max-age=86400"})


async def icon(request):
    from starlette.responses import Response
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png"), "rb") as f:
            data = f.read()
    except OSError:
        return Response(status_code=404)
    return Response(data, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})


def attach(app) -> None:
    """Put the sign-in routes ahead of everything else on Gradio's FastAPI app."""
    from starlette.routing import Route
    from vedic_mcp import pages
    app.router.routes[0:0] = pages.routes() + [Route("/icon.png", icon), Route("/favicon.ico", icon),
                              Route("/apple-touch-icon.png", icon), Route("/auth", landing),
                              Route("/chitra-fonts.css", fonts), Route("/chitra-p.webp", painting), Route("/chitra-l.webp", painting), Route("/auth/", landing),
                              Route("/auth/orcid/login", login), Route("/auth/orcid/callback", callback),
                              Route("/auth/github/login", github_login), Route("/auth/github/callback", github_callback),
                              Route("/auth/google/login", google_login), Route("/auth/google/callback", google_callback)]


def ui() -> None:
    """Account tab (call inside a Blocks/Tabs context)."""
    import gradio as gr
    link = base_url() + "/auth"
    gr.Markdown("## Account\nSign in to save your birth details and get a private token for AI "
                f"tools.\n\n<a href=\"{link}\" target=\"_blank\" rel=\"noopener\">Sign in</a>")


# ------------------------------------------------------------------ tools
def _who(token: str = "", request=None) -> str:
    """Signed-in identity from the connector (verified by the gate) or, failing that, the pasted token."""
    from vedic_mcp import oauth
    return oauth.identity_from_request(request) or storage.orcid_for_token(token)


_DOWN = ("Saved profiles cannot be reached right now; nothing is lost. Pass the birth date, time and place to go on, "
         "or try again in a minute.")


def resolve_birth(natal_iso: str = "", lat: float = 0.0, lon: float = 0.0, token: str = "", request=None):
    """Birth data for a tool call: explicit values win; otherwise the signed-in user's saved profile."""
    if natal_iso and str(natal_iso).strip():
        return natal_iso.strip(), float(lat), float(lon), "request"
    try:
        orcid = _who(token, request)
    except storage.StorageDown:
        raise RuntimeError(_DOWN) from None
    except Exception:  # noqa: BLE001
        raise ValueError("No birth data given. Pass natal_datetime_iso, natal_latitude and natal_longitude, "
                         "or sign in (connector) and call save_profile once.") from None
    try:
        prof = storage.get_profile(orcid)
    except storage.StorageDown:
        raise RuntimeError(_DOWN) from None
    if not prof:
        raise ValueError("No saved profile yet: call save_profile once, or pass the birth data.")
    return prof["birth_iso"], float(prof["latitude"]), float(prof["longitude"]), "saved_profile"


def save_profile(natal_datetime_iso: str, natal_latitude: float, natal_longitude: float,
                 label: str = "", place: str = "", token: str = "", request=None) -> dict:
    core._parse_dt(natal_datetime_iso)  # raises a clear error if the offset is missing
    if not (-90 <= float(natal_latitude) <= 90 and -180 <= float(natal_longitude) <= 180):
        raise ValueError("latitude must be -90..90 and longitude -180..180")
    orcid = _who(token, request)
    row = storage.save_profile(orcid, label[:80], natal_datetime_iso, float(natal_latitude),
                               float(natal_longitude), place[:120])
    storage.clear_computed(orcid)  # cached results belonged to the old birth details
    return {"saved": True, "orcid": orcid, "profile": {k: row[k] for k in
            ("label", "birth_iso", "latitude", "longitude", "place")}}


def my_profile(token: str = "", request=None) -> dict:
    orcid = _who(token, request)
    prof = storage.get_profile(orcid)
    feed = storage.get_computed(orcid, "feed")
    return {"orcid": orcid, "profile": prof,
            "updates_computed_through": feed["computed_through"] if feed else None,
            "note": None if prof else "No profile saved yet: call save_profile."}


def forget_me(token: str = "", confirm: str = "", request=None) -> dict:
    orcid = _who(token, request)
    if confirm != "DELETE":
        return {"deleted": False, "note": 'Pass confirm="DELETE" to erase your profile, caches and sign-in.'}
    storage.delete_user(orcid)
    return {"deleted": True}


def _today_ist() -> datetime:
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).replace(hour=0, minute=0, second=0, microsecond=0)


def my_updates(token: str = "", horizon_days: int = 30, include_stored: bool = False, reset: bool = False,
               request=None) -> dict:
    """Moon and planet events from your saved profile, returning only what is new since the last call."""
    from vedic_mcp import forecast
    orcid = _who(token, request)
    prof = storage.get_profile(orcid)
    if not prof:
        raise ValueError("No profile saved yet: call save_profile first.")
    horizon = max(1, min(int(horizon_days), 90))
    today = _today_ist()
    end = today + timedelta(days=horizon)
    cache = None if reset else storage.get_computed(orcid, "feed")
    start = today
    if cache and cache.get("computed_through"):
        start = max(today, datetime.strptime(cache["computed_through"], "%Y-%m-%d").replace(tzinfo=today.tzinfo))
    now_s = datetime.now(today.tzinfo).strftime("%Y-%m-%d %H:%M")
    stored = [e for e in (cache or {}).get("payload", {}).get("events", []) if e["time_ist"] >= now_s]
    days = (end - start).days
    if days < 1:
        out = {"up_to_date_through": start.strftime("%Y-%m-%d"), "new_events": [],
               "note": "Nothing new: everything up to the horizon was already returned."}
    else:
        args = (prof["birth_iso"], prof["latitude"], prof["longitude"], start.strftime("%Y-%m-%d"), days)
        new = []
        moon = forecast.moon_forecast(*args)
        new += [{"body": "Moon", **e} for e in moon["events"]]
        slow = forecast.transit_events(*args)
        new += slow["events"]
        new.sort(key=lambda e: e["time_ist"])
        new = [e for e in new if e["time_ist"] >= now_s]
        stored += new
        storage.put_computed(orcid, "feed", end.strftime("%Y-%m-%d"), {"events": stored[-1500:]})
        out = {"window_ist": f"{start:%Y-%m-%d} to {end:%Y-%m-%d}", "new_events": new,
               "moon_at_start": moon["moon_at_start"],
               "note": "Only events not returned before. Call again later for more; reset=true recomputes."}
    if include_stored:
        out["stored_upcoming"] = stored
    out["computed_through"] = end.strftime("%Y-%m-%d") if days >= 1 else out["up_to_date_through"]
    return out
