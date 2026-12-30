"""The ZIP for OpenAI must name real tools and stay inside the portal's limits."""
import json
import os
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from build_openai_plugin import build  # noqa: E402
from vedic_mcp import api_tools  # noqa: E402

with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "p.zip")
    build(path)
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        manifest = json.loads(z.read("plugin.json"))
        mcp = json.loads(z.read("mcp.json"))

openai = manifest["extensions"]["com.openai"]
face = openai["interface"]
assert len(face["displayName"]) <= 30 and len(face["shortDescription"]) <= 30
assert len(face["defaultPrompt"]) <= 3 and all(len(p) <= 128 for p in face["defaultPrompt"])
for key in ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL"):
    assert face[key].startswith("https://vedic.devayana.dev/"), key
assert face["logo"].lstrip("./") in names
assert mcp["mcpServers"]["vedic-mcp"]["url"] == "https://vedic.devayana.dev/mcp"

cases = openai["review"]["test_cases"]
assert len(cases["positive"]) == 5 and len(cases["negative"]) == 3
tools = {f.__name__ for f in api_tools.TOOLS}
for case in cases["positive"]:
    assert set(case["tools_triggered"]) <= tools, case["tools_triggered"]
print("test_openai_package: OK")
