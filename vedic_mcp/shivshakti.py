"""shivshakti.py - the Shiv Shakti engine: two tool sets behind one connector.

Shiv, the still core, is always listed. Shakti, the moving one, holds every other calculator and stays out of the list,
which keeps it short for the model; find_calculation looks one up and run_calculation runs it. Every tool still answers
when called by its own name, so apps that remember the old list keep working. VEDIC_TOOLSET=all lists everything.

What must be in Shiv: tools that change data or reach the internet (so run_calculation can honestly be read-only),
cards and pictures (an app needs their entry in the list to draw them), and what most questions start with.
"""
from __future__ import annotations

import inspect
import json
import math
import os
import re
from collections import Counter
from functools import lru_cache

SHIV = frozenset("""start_consultation outlook jyotisha_context transit_now transit_events vimshottari_dasha
panchanga planet_positions saturn_cycles
show_chart show_transits show_dasha show_today show_strength show_scene render_chart_image apply_video
save_profile my_profile my_updates forget_me report_issue record_reading record_outcome whats_new
find_calculation run_calculation""".split())

# Words people use that the tool texts do not.
ALIASES = {
    "shani": "saturn sade sati", "sani": "saturn sade sati", "sadesati": "sade sati saturn", "kundli": "chart natal", "kundali": "chart natal",
    "navamsa": "divisional d9 varga", "navamsha": "divisional d9 varga", "dashamsha": "divisional d10 varga",
    "lucky": "muhurta activity days", "auspicious": "muhurta activity days", "shubh": "muhurta activity days",
    "wedding": "marriage muhurta", "shaadi": "marriage muhurta", "remedy": "upaya remedies", "remedies": "upaya", "upay": "upaya remedies",
    "tithi": "panchanga almanac", "panchang": "panchanga almanac", "strong": "strength shadbala", "weak": "strength shadbala",
    "accurate": "ambiguity reliable", "wrong": "ambiguity reliable", "software": "ambiguity convention", "grahan": "eclipse",
    "soul": "atmakaraka spiritual", "star": "nakshatra", "bindu": "ashtakavarga", "points": "ashtakavarga bindu",
    "horary": "prashna", "gochar": "transit", "yog": "yoga", "image": "arudha", "reputation": "arudha",
}
STOP = set("a an and are at be by can did do does for from how i in is it me my of on or our show tell that the their this to "
           "what when where which who will with you your use call user tool chart".split())


def enabled() -> bool:
    return os.environ.get("VEDIC_TOOLSET", "").strip().lower() != "all"


def visible(name: str) -> bool:
    return not enabled() or name in SHIV


def _words(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w in STOP:
            continue
        out.append(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w)
    return out


def _tools(everything: bool = False) -> dict:
    from vedic_mcp import api_tools
    return {f.__name__: f for f in api_tools.TOOLS if (everything or f.__name__ not in SHIV)
            and f.__name__ not in ("find_calculation", "run_calculation")}


@lru_cache(maxsize=1)
def _index():
    from vedic_mcp import toolmeta
    docs = {}
    for name, fn in _tools(True).items():
        lead = " ".join([name.replace("_", " "), toolmeta.TABLE[name][0]])
        body = " ".join([toolmeta.GUIDE.get(name, ("", ""))[0], (fn.__doc__ or "").split("Args:")[0]])
        docs[name] = Counter(_words(lead) * 3 + _words(body))
    seen = Counter(w for d in docs.values() for w in d)
    return docs, {w: math.log(1 + len(docs) / n) for w, n in seen.items()}


def _arguments(fn) -> dict:
    notes = dict(re.findall(r"^\s+(\w+): (.+)$", (fn.__doc__ or "").partition("Args:")[2], re.M))
    out = {}
    for p in inspect.signature(fn).parameters.values():
        if p.name in ("request", "token"):
            continue
        kind = getattr(p.annotation, "__name__", str(p.annotation))
        need = "required" if p.default is inspect.Parameter.empty else f"default {p.default!r}"
        out[p.name] = f"{kind}, {need}. {notes.get(p.name, '')}".strip()
    return out


def find_calculation(need: str, limit: int = 4) -> dict:
    from vedic_mcp import toolmeta
    raw = _words(str(need)[:400])
    words = raw + [w for r in re.findall(r"[a-z0-9]+", str(need).lower()[:400]) for w in _words(ALIASES.get(r, ""))]
    docs, rarity = _index()
    if not words:
        raise ValueError("need is required: say what you want to work out, in a few words")
    score = {n: sum(rarity.get(w, 0) * d[w] / (d[w] + 1.5) for w in set(words)) for n, d in docs.items()}
    best = sorted((n for n in score if score[n] > 0), key=lambda n: (-score[n], n))[:max(1, min(int(limit), 8))]
    fns = _tools()
    return {"tools": [{"name": n, "title": toolmeta.TABLE[n][0], "when": toolmeta.GUIDE[n][0],
                       **({"arguments": _arguments(fns[n])} if n in fns else {"note": "already in your list: call it directly"})}
                      for n in best],
            "next_step": "Run one with run_calculation(name, arguments), or directly if it is in your list. Birth details may be left out when a profile is saved."
                         if best else "Nothing matched. Try other words, or pick from all_names.",
            **({} if best else {"all_names": sorted(fns)})}


def run_calculation(name: str, arguments: str = "", token: str = "", request=None) -> str:
    """Run one tool of Shakti and return its own reply."""
    fns = _tools()
    if name in SHIV:
        raise ValueError(f"{name} is already in your tool list: call it directly")
    if name not in fns:
        raise ValueError(f"no tool called {str(name)[:60]!r}: use find_calculation")
    try:
        args = json.loads(arguments) if isinstance(arguments, str) and arguments.strip() else (arguments or {})
    except json.JSONDecodeError as exc:
        raise ValueError(f"arguments must be a JSON object, such as {{\"days\": 30}} ({exc.msg})") from None
    if not isinstance(args, dict):
        raise ValueError("arguments must be a JSON object")
    fn = fns[name]
    params = inspect.signature(fn).parameters
    allowed = [p for p in params if p not in ("request", "token")]
    unknown = sorted(set(args) - set(allowed))
    if unknown:
        raise ValueError(f"{name} has no argument {', '.join(unknown)[:80]}. It takes: {', '.join(allowed)}")
    missing = [p for p in allowed if params[p].default is inspect.Parameter.empty and p not in args]
    if missing:
        raise ValueError(f"{name} needs {', '.join(missing)}")
    clean = {}
    for k, v in args.items():
        want = params[k].annotation
        want = {"str": str, "int": int, "float": float, "bool": bool}.get(want, want)
        try:
            if want is bool:
                v = v if isinstance(v, bool) else str(v).strip().lower() in ("true", "1", "yes")
            elif want in (int, float, str):
                v = want(v)
        except (TypeError, ValueError):
            raise ValueError(f"{k} must be {want.__name__}") from None
        clean[k] = v
    if "token" in params:
        clean["token"] = token
    if "request" in params:
        clean["request"] = request
    return fn(**clean)
