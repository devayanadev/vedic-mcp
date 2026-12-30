"""Guided consultation: care first, consent before saving, changes need a reason."""
import pytest

from vedic_mcp import consultation, news


def test_distress_stops_the_reading():
    r = consultation.start_consultation("will it ever get better", distressed=True)
    assert r["mode"] == "care_first" and "14416" in r["next_step"]


def test_anonymous_gets_rules_and_no_history():
    r = consultation.start_consultation("when might I marry", level="expert")
    assert r["level"] == "new" and r["earlier_readings"] == [] and "Not signed in" in r["history_note"]


def test_nothing_is_saved_without_a_yes():
    assert consultation.record_reading("A change around 2022", False)["saved"] is False


def test_changing_advice_needs_a_reason():
    with pytest.raises(ValueError):
        consultation.record_reading("Later than I said", True, replaces_id=3)


def test_outcome_must_be_known():
    with pytest.raises(ValueError):
        consultation.record_outcome(1, "kind of")


def test_whats_new_has_a_version():
    assert news.whats_new()["version"]
