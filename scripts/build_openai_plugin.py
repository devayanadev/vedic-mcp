"""Build the ZIP to upload to OpenAI: the manifest, the server address, the skill and the logo."""
import json
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(out: str) -> None:
    with open(os.path.join(ROOT, "server.json"), encoding="utf-8") as f:
        url = json.load(f)["remotes"][0]["url"]
    mcp = {"$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
           "mcpServers": {"vedic-mcp": {"type": "streamable-http", "url": url}}}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(ROOT, "submission", "openai-plugin.json"), "plugin.json")
        z.writestr("mcp.json", json.dumps(mcp, indent=2))
        z.write(os.path.join(ROOT, "plugin", "skills", "vedic-astrology", "SKILL.md"), "skills/vedic-astrology/SKILL.md")
        z.write(os.path.join(ROOT, "vedic_mcp", "icon.png"), "assets/logo.png")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "vedic-mcp-openai.zip")
