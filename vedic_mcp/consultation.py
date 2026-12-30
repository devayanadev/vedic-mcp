"""consultation.py - the server leads a consultation; the AI does the talking.

The server never sees the chat, so it can only hand the AI its next step and keep what the AI reports back.
Readings are saved only for a signed-in user who said yes. A changed reading keeps the old one and says why,
and a miss stays a miss.
"""
from vedic_mcp import debug

LEVELS = ("new", "curious", "practitioner")
KINDS = ("past_claim", "advice", "window")
OUTCOMES = ("hit", "miss", "partly", "unclear")

RULES = [
    "Care first. People often arrive worried: be warm, never use fear or urgency, never push costly remedies.",
    "Before looking ahead, test the chart on the past: give one claim with a year and an area of life, then ask "
    "yes or no and what really happened. Commit to the claim before hearing their story.",
    "A 'no' is a miss. Say sorry plainly, record it, ask what happened. An explanation found afterwards is not a hit.",
    "Answer with its conditions ('yes, but...'), with a window and its uncertainty, never a promise.",
    "Never change earlier advice silently: say what you said before, what you say now and why.",
    "Adapt openly to their language, knowledge and pace. Keep no hidden profile. Ask for their location only "
    "when a calculation needs it.",
    "Gentle play (such as 'the side you hide') is fine only if they are relaxed; say it is play.",
    "Intimate or health topics: answer frankly if the adult asks; a chart cannot diagnose, so point to a doctor.",
]

_TONE = {
    "new": "Use everyday words and no astrology terms unless asked.",
    "curious": "Name the planet or period and explain it in one line.",
    "practitioner": "Use houses, vargas and dashas, and show the reasoning.",
}


def _who(token, request):
    return debug._identity(token, request)


def start_consultation(question: str, level: str = "new", language: str = "", distressed: bool = False,
                       token: str = "", request=None) -> dict:
    level = level if level in LEVELS else "new"
    if distressed:
        return {"mode": "care_first", "next_step": "Do not predict or read the chart now. Listen, and ask what is "
                "happening. If they may be in danger, give a crisis line (India: Tele-MANAS 14416, or local "
                "emergency services). Return to the chart only when they want to.", "rules": RULES[:1]}
    out = {"mode": "consult", "level": level, "tone": _TONE[level], "language": language[:40], "rules": RULES,
           "next_step": "Get the birth details needed (ask about one person only, the one the question concerns). "
                        "Use vimshottari_dasha to pick one past period, state one dated claim, and ask yes or no "
                        "and what happened. Save it with record_reading only if they agree to saving.",
           "earlier_readings": []}
    who = _who(token, request)
    if who:
        try:
            from vedic_mcp import storage
            out["earlier_readings"] = storage.list_readings(who, 20)
        except Exception as exc:  # noqa: BLE001 - a consultation works without history
            out["history_note"] = f"Earlier readings could not be loaded ({type(exc).__name__})."
    else:
        out["history_note"] = "Not signed in: nothing is saved, so keep earlier statements from this chat."
    return out


def record_reading(statement: str, user_agreed: bool, kind: str = "advice", basis: str = "", replaces_id: int = 0,
                   reason_for_change: str = "", token: str = "", request=None) -> dict:
    statement = debug.redact(str(statement or "").strip())[:600]
    if len(statement) < 5:
        raise ValueError("statement is required: what you told the user")
    if not user_agreed:
        return {"saved": False, "note": "Not saved: ask the user first."}
    if replaces_id and not str(reason_for_change).strip():
        raise ValueError("reason_for_change is required when a reading replaces an earlier one")
    who = _who(token, request)
    if not who:
        return {"saved": False, "note": "Not signed in, so nothing is saved."}
    from vedic_mcp import storage
    row = storage.add_reading({"orcid": who, "kind": kind if kind in KINDS else "advice", "statement": statement,
                               "basis": str(basis)[:200], "replaces_id": int(replaces_id) or None,
                               "reason_for_change": debug.redact(str(reason_for_change))[:300] or None})
    return {"saved": True, "id": row.get("id")}


def record_outcome(reading_id: int, outcome: str, what_happened: str = "", token: str = "", request=None) -> dict:
    if outcome not in OUTCOMES:
        raise ValueError(f"outcome must be one of {', '.join(OUTCOMES)}")
    who = _who(token, request)
    if not who:
        return {"saved": False, "note": "Not signed in, so nothing is saved."}
    from vedic_mcp import storage
    done = storage.set_outcome(who, int(reading_id), outcome, debug.redact(str(what_happened))[:600])
    return {"saved": done, "note": None if done else "No reading of yours has that id."}
