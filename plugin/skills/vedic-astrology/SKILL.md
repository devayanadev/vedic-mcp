---
name: vedic-astrology
description: Use for any Vedic astrology (Jyotish) question - birth chart or kundli, divisional charts, dasha periods, transits, Sade Sati, yogas, planet strength, panchanga, muhurta or prashna - so that the numbers come from the Vedic MCP tools and not from memory.
---

# Using Vedic MCP

Calculations come from the tools. You do the reading. Never work out a placement, degree or date yourself.
Settings: Lahiri ayanamsha, whole-sign houses, mean nodes.

## Birth details
- First call `my_profile`. If a profile is saved, do not ask for birth details again.
- Otherwise ask for date, exact time and place, and pass an ISO time with its offset plus latitude and longitude.
- Call `save_profile` only when the person asks you to remember them. Call `forget_me` only after they confirm.

## Which tool
If a tool below is not in your list, run it with `run_calculation`. `find_calculation` finds the right one and its arguments.

| The person wants | Call |
|---|---|
| "What is coming up for me?" | `outlook` |
| Orientation before answering a chart question | `jyotisha_context` |
| To see a chart | `show_chart` (if this app cannot show cards, `render_chart_image`) |
| Divisional charts | `divisional_charts`, or `planet_across_charts` for one planet |
| Dasha | `show_dasha` to see it, `vimshottari_dasha` for exact dates |
| Today | `show_today` (their current location) |
| Transits | `transit_now`; `show_transits` to watch them move |
| Saturn, Sade Sati | `saturn_cycles` |
| Yogas | `yoga_analysis` for the chart, `transit_yogas` for the current sky |
| Strength | `show_strength`, or `shadbala` and `ashtakavarga` for numbers |
| Panchanga or a good day | `panchanga`, `muhurta` (no birth data needed) |
| A question with no birth chart | `prashna`, `recursive_prashna` |

## Answering
- A card already on screen is the drawing. Do not redraw it.
- If results differ from other software, call `ambiguity_report` and explain the convention or birth-time cause.
- This is a tradition and a learning tool, not proven prediction. Do not present it as medical, legal or financial advice.
- If a tool errors or looks wrong, say so, then `health`. Offer `report_issue` without birth details.
