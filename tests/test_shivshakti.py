"""Shiv is short and safe; Shakti is reachable, read-only and gives the same answers."""
import json

import pytest

from vedic_mcp import api_tools, shivshakti, toolmeta

ALL = {f.__name__: f for f in api_tools.TOOLS}
TWO = sorted(set(ALL) - shivshakti.SHIV)
BIRTH = dict(natal_datetime_iso="2000-01-01T06:30:00+05:30", natal_latitude=28.6139, natal_longitude=77.209)


def test_shiv_names_exist_and_the_list_is_short():
    assert shivshakti.SHIV <= set(ALL) and len(shivshakti.SHIV) <= 28


def test_shakti_only_calculates():
    for n in TWO:
        a = toolmeta.annotations_for(n)
        assert a["readOnlyHint"] and not a["openWorldHint"], n
        assert not getattr(ALL[n], "_mcp_meta", None) and not getattr(ALL[n], "image_output", False), n


@pytest.mark.parametrize("name,args", [("eclipse_analysis", {}), ("divisional_charts", {"charts": "D9"}), ("moon_forecast", {"days": "5"})])
def test_same_answer_through_either_door(name, args):
    typed = {k: int(v) if k == "days" else v for k, v in args.items()}
    a = json.loads(api_tools.run_calculation(name, json.dumps({**BIRTH, **args})))
    b = json.loads(ALL[name](**BIRTH, **typed))
    assert a["status"] == b["status"] == "ok" and a.keys() == b.keys()


@pytest.mark.parametrize("name,args,say", [
    ("nope", "", "find_calculation"), ("forget_me", "", "directly"), ("shadbala", "{bad", "JSON"), ("shadbala", "[1]", "JSON object"),
    ("shadbala", '{"foo": 1}', "has no argument"), ("shadbala", '{"token": "x"}', "has no argument"),
    ("planet_across_charts", "", "needs"), ("shadbala", '{"natal_latitude": "north"}', "must be float")])
def test_mistakes_come_back_as_clear_errors(name, args, say):
    r = json.loads(api_tools.run_calculation(name, args))
    assert r["status"] == "failed" and say in json.dumps(r)


# Written by us, so this guards against regressions. It is not proof that real people's questions work.
@pytest.mark.parametrize("need,want", [
    ("is sade sati running", "saturn_cycles"), ("shani ki dasha kab khatam hogi sadesati", "saturn_cycles"), ("navamsa chart", "divisional_charts"),
    ("good day to start a business", "muhurta"), ("shaadi ke liye shubh din", "muhurta"), ("next eclipse and my chart", "eclipse_analysis"),
    ("which yogas do I have", "yoga_analysis"), ("remedies for a weak planet", "upaya_analysis"), ("why does another software differ", "ambiguity_report"),
    ("nakshatra of my moon", "nakshatra_analysis"), ("tithi today", "panchanga"), ("ashtakavarga points per house", "ashtakavarga"),
    ("horary question without birth details", "prashna"), ("arudha lagna public image", "arudha_analysis"), ("seventh from the seventh house", "bhavat_bhavam"),
    ("moon sign changes this month", "moon_forecast"), ("atmakaraka and spiritual path", "spiritual_analysis"), ("shadbala numbers", "shadbala")])
def test_find_calculation_offers_the_right_one(need, want):
    got = [t["name"] for t in json.loads(api_tools.find_calculation(need))["data"]["tools"]]
    assert want in got, got


def test_no_match_still_leaves_a_way_forward():
    assert json.loads(api_tools.find_calculation("zzzz qqqq"))["data"]["all_names"] == TWO


def test_over_a_real_client_the_list_is_shiv_and_both_doors_open():
    import asyncio, os, socket, subprocess, sys, time
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = dict(os.environ, PYTHONPATH=root, SYSTEM="spaces", SPACE_ID="dev2180/vedic-mcp-space", ORCID_CLIENT_SECRET="t")
    p = subprocess.Popen([sys.executable, "-c", f"from vedic_mcp.app import main; main(local=True, port={port})"],
                         env=env, cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    async def go():
        async with streamablehttp_client(f"http://127.0.0.1:{port}/gradio_api/mcp/") as (r, w, _):
            async with ClientSession(r, w) as c:
                await c.initialize()
                names = {t.name for t in (await c.list_tools()).tools}
                assert names == shivshakti.SHIV
                found = json.loads((await c.call_tool("find_calculation", {"need": "next eclipse"})).content[0].text)
                name = found["data"]["tools"][0]["name"]
                used = json.loads((await c.call_tool("run_calculation", {"name": name, "arguments": json.dumps(BIRTH)})).content[0].text)
                direct = json.loads((await c.call_tool(name, BIRTH)).content[0].text)   # an app with the old list
                assert name == "eclipse_analysis" and used["status"] == direct["status"] == "ok"
    try:
        for _ in range(120):
            try:
                socket.create_connection(("127.0.0.1", port), 1).close()
                break
            except OSError:
                time.sleep(1)
        asyncio.run(go())
    finally:
        p.terminate()
        p.wait(10)
