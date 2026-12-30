"""The plugin points at the same server as server.json and names only tools that exist."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from vedic_mcp import toolmeta


def _load(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return json.load(f)


def test_both_configs_use_the_published_address():
    url = _load("server.json")["remotes"][0]["url"]
    assert _load("plugin", ".mcp.json")["mcpServers"]["vedic-mcp"]["url"] == url
    assert _load("plugin", "mcp_config.json")["mcpServers"]["vedic-mcp"]["serverUrl"] == url
    assert _load("plugin", "plugin.json")["name"] == _load("plugin", ".claude-plugin", "plugin.json")["name"]


def test_skill_names_only_real_tools():
    with open(os.path.join(ROOT, "plugin", "skills", "vedic-astrology", "SKILL.md"), encoding="utf-8") as f:
        named = set(re.findall(r"`([a-z_]+)`", f.read()))
    assert named and not named - set(toolmeta.TABLE)
