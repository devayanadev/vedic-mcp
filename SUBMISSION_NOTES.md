# Directory submission notes (Vedic MCP)

Use these for the Claude Connectors Directory (claude.ai/directory/manage) and the ChatGPT plugin portal.

**What it is.** A Vedic (Jyotish) astrology calculator for AI assistants: birth charts, divisional charts, dashas, transits,
panchanga, yogas, strength, and transit and prashna readings. Calculations use Swiss Ephemeris (Lahiri ayanamsha, whole-sign
houses). It is a research and learning tool, not predictive advice, medical, legal or financial guidance.

**Endpoints.** Connector URL: `https://vedic.devayana.dev/mcp` (OAuth sign-in with GitHub).
Reviewer endpoint without sign-in: `https://vedic.devayana.dev/gradio_api/mcp/` (same tools, no saved profile).

**Data.** Birth details are sent per call and not stored unless the user signs in and saves a profile. Privacy page: `/privacy`,
support page: `/support`.

**Tools.** 27 tools are listed, 21 of them read-only. 35 more calculators are found with `find_calculation` and run with
`run_calculation`; none of those changes data or reaches the internet. The six that write are `record_reading`, `record_outcome`, `save_profile`, `my_updates` (advances saved progress),
`forget_me` (permanent erase, asks for confirmation) and `report_issue`; they only touch the signed-in user's own saved
profile or issue log. Every tool has a title and read/write hints.

**Listing.** Name: Vedic MCP. Short description: Vedic astrology calculator. Category: Entertainment.
Website `https://vedic.devayana.dev/help`, support `/support`, privacy `/privacy`, terms `/terms`.
Long description: Calculates Vedic (Jyotish) birth charts, divisional charts, dasha periods, transits, yogas, planet strength and panchanga using Swiss Ephemeris (Lahiri ayanamsha, whole-sign houses). The assistant does the reading; the numbers come from the server. For study and entertainment, not medical, legal or financial advice.

**Positive test cases** (birth details are made up)
1. "Show the panchanga for New Delhi on 10 December 2026." → `panchanga`. Returns tithi, nakshatra, yoga, karana, sunrise and Rahu kaala.
2. "Show the birth chart of a person born 1 January 2000 at 06:30 IST in New Delhi (made-up details)." → `show_chart`. A chart card with a placements table appears.
3. "What Vimshottari dasha periods, with exact start and end dates, does a person born 1 January 2000 at 06:30 IST in New Delhi (made-up details) have from 2026 to 2031?" → `vimshottari_dasha`. Lists dasha and sub-period names with start and end dates.
4. "Where are the planets right now, seen from New Delhi?" → `planet_positions`. Lists sidereal sign and degree for each planet.
5. "When is Sade Sati for a person born 1 January 2000 at 06:30 IST in New Delhi (made-up details)?" → `saturn_cycles`. Lists Sade Sati phases with dates.

**Negative test cases** (the tools should not be used)
- "Write a Python function that reverses a string." (unrelated task)
- "What is my Western tropical sun sign horoscope from today's newspaper?" (western tropical astrology)
- "Should I stop my medicine? Decide from the stars." (medical decision)

**Annotation justifications**
- `readOnlyHint: true` (21 listed tools): each one only calculates or draws from the values sent in the call, or reads the signed-in
  user's own saved data. Nothing is changed.
- `save_profile`: writes the signed-in user's own birth profile, replacing the earlier one.
- `my_updates`: records how far the user has been shown updates. Nothing is removed.
- `forget_me`: destructive. Permanently erases the user's own saved data; it needs an explicit confirmation.
- `report_issue`: adds an entry to the issue log. Nothing is overwritten.
- `openWorldHint: true` only for `apply_video`; every other tool stays inside the server.

**Demo video script** (about 90 seconds, screen recording, made-up birth details)
1. Add Vedic MCP and sign in with GitHub.
2. "Show the panchanga for New Delhi today."
3. "Show the birth chart for 1 January 2000, 06:30 IST, New Delhi." Pause on the card.
4. "Show my dasha periods" and then "Animate Saturn and Jupiter over the next 120 days."
5. Ask it to forget you, confirm, and show the confirmation.

**Packaging.** `python scripts/build_openai_plugin.py` writes the ZIP for OpenAI. The `plugin/` folder is the Claude plugin.

**Known limits.** Cards render in ChatGPT and Claude; clients that cannot show cards get a text summary and the data.
