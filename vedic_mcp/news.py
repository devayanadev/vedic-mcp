"""news.py - what changed, what to try and what is coming. Edit this text with each release."""
from vedic_mcp import core

NEW = ["The Shiv Shakti engine: everyday tools are always ready, and specialist ones wake only when a question needs them.",
       "Guided consultations: the chart is checked against your past before looking ahead.",
       "If you sign in and agree, earlier readings are remembered and changes are explained."]
TRY = ["'When is a good time for my marriage? Check my past first.'", "'What did you tell me last time?'",
       "'Send a feature idea: ...'"]
COMING = ["More topics for guided consultations."]


def whats_new() -> dict:
    return {"version": core.VERSION, "new": NEW, "try_asking": TRY, "coming_soon": COMING,
            "requests": "To send an idea, show the user the exact text, and on their yes call report_issue with "
                        "severity 'missing_feature'. Leave out names and birth details."}
