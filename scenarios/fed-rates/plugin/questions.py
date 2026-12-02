"""Question text for the fed-rates domain. The core asks whatever a scenario plugin supplies."""

from __future__ import annotations

# Atomic Noul questions recorded alongside the Choice (not used to invent the forecast).
ATOMIC_NOULS = {
    "statement_hawkish": "Does the latest FOMC statement signal that higher policy rates are likely soon?",
    "inflation_well_above_2": "Is core inflation (PCE preferred, otherwise CPI) well above the 2% goal?",
    "labor_weakening": "Is the labour market weakening (unemployment rising or payrolls soft)?",
    "shock_present": "Is a material shock present (pandemic, bank stress, financial turmoil)?",
}

FORECAST_INSTRUCTIONS = """\
Based only on the state, what will the net change in the FOMC's federal funds target range be
between the as-of date and the forecast date?

Use the documents, the derived facts, and any rule-analysis outputs in the state. Do not use
knowledge of events after the as-of date, including what the Federal Reserve actually decided later.

The forecast is the NET change over every decision between the as-of date and the forecast date.
An SEP year-end median is a calendar-year projection, not the forecast-date outcome.
A single-meeting question uses the same buckets: the net change is that meeting's decision.
"""

CHOICE_CRITERIA = {
    "Cut 100+ bp": (
        "The target range at the forecast date is 100 basis points or more lower than on the as-of date (net)."
    ),
    "Cut 75 bp": "The range is 75 basis points lower at the forecast date (net).",
    "Cut 50 bp": "The range is 50 basis points lower at the forecast date (net).",
    "Cut 25 bp": "The range is 25 basis points lower at the forecast date (net).",
    "No change": "The range at the forecast date is the same as on the as-of date (net 0 bp).",
    "Hold": "The target range is unchanged at this meeting.",
    "Hike 25 bp": "The range is 25 basis points higher (net).",
    "Hike 50 bp": "The range is 50 basis points higher (net).",
    "Hike 75+ bp": "The range is 75 basis points or more higher (net).",
}
