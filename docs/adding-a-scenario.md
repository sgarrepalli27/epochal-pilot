# Adding a scenario

A scenario is a folder in `scenarios/`. `epochal-pilot list` finds any folder containing `scenario.json`.

```bash
epochal-pilot new my-scenario        # scaffold scenario.json, events.csv, prompts, README
epochal-pilot validate my-scenario   # schema, dates vs model cutoffs, wording, context leaks
epochal-pilot run my-scenario --dry-run
```

## scenario.json

| Key | Default | Meaning |
|---|---|---|
| `description` | `""` | One line shown by `epochal-pilot list` |
| `events` | `events.csv` | Events file name |
| `choices` | none | Shared options, if not given per event |
| `lead_days` | 7 | as-of = event date minus this many days (override with `--lead-days`) |
| `modes` | `["gated"]` | `gated` (as-of context) and/or `ungated` (memory only) |
| `prompts` | `prompt_<mode>.md` | Template file per mode |
| `shuffle` | `true` | Shuffle options per event (seeded by `--seed`) |
| `num_results` | 10 | Search results per query (1-10; 10 costs the same single request) |
| `max_fetches` | 2 | Full-page fetches per event for results with under 300 characters of text |
| `published_after_days` | 30 | Only search pages published within this many days before the as-of date; `null` = no limit |
| `categories` | `[]` (all) | Epochal verticals: `news`, `finance` (SEC filings), `legal`, `publications`, `companies`, `people`, `maps` |
| `domains` / `exclude_domains` | `[]` | Restrict to / exclude sites (up to 200 entries combined, no overlap) |
| `public_context` | none | Folder with a public-domain context pack (`index.json` + `docs/`), enables `--context public` |
| `baselines` | `{}` | See below |
| `context_chars_per_doc` | 3000 | Characters of each context document shown to the model |
| `directions` / `choice_bp` | none | Map each choice to `down`/`hold`/`up` and to a size in bp: adds direction accuracy and mean abs. error |
| `domain` | none | Folder under the scenario (usually `plugin`) whose `__init__.py` defines `DOMAIN` |
| `default_set` / `sets` | none | Named calendars inside one scenario. `run` uses `default_set` unless you pass `--set` |

### Baselines

```json
"baselines": {
  "constant": {"no-change": "Hold"},
  "persistence_column": "previous_outcome",
  "majority": true,
  "uniform": true
}
```

- `constant`: always predicts the named option.
- `persistence_column`: predicts the value in that CSV column (for example the previous outcome).
- `majority`: always predicts the most common outcome in the evaluated events. It uses hindsight,
  so it is flagged `(hindsight)` and never used as the skill-score reference.
- `uniform`: equal probability on every option.

## events.csv

| Column | Required | Notes |
|---|---|---|
| `id` | yes | Unique, stable (it seeds the option shuffle) |
| `event_date` | yes | `YYYY-MM-DD`, the day the outcome became known |
| `question` | yes | A forecast in the **future tense** ("will ...?"), without the answer; `validate` flags past tense |
| `outcome` | yes | Must equal one of the choices exactly; may be blank only when `status` is `live` |
| `source_url` | yes | Public page that states the outcome |
| `choices` | if no shared choices | Pipe-separated, 2–8 options |
| `search_query` | no | Seed query for Epochal (defaults to the question) |
| `contested` | no | `1` marks an event as contested for `epochal-pilot plan` |
| `as_of` | no | `YYYY-MM-DD`: a fixed as-of date for this event (rolling calendars); `lead_days` is then ignored |
| `status` | no | `live` = the outcome is not known yet: `run --mode live` forecasts it, `score` grades it later |
| `tags` | no | Pipe-separated labels; `--only <tag>` selects them in `run` and `plan` (e.g. `turning-point`) |
| other columns | no | Available in templates as `$column` |

## Prompt templates

Python `string.Template` syntax. Variables:

| Variable | Value |
|---|---|
| `$today` | as-of date (`YYYY-MM-DD`) |
| `$as_of` | as-of timestamp sent to Epochal |
| `$context` | Retrieved documents (gated mode) |
| `$question` | The event question |
| `$options` | Lettered, shuffled options |
| `$letters` | e.g. `A/B/C/D` |
| `$response_format` | The required JSON answer format; include it |

## Public context packs (optional)

`public_context/index.json` lists documents (`id`, `kind`, `published` as `YYYY-MM-DD`, `title`,
`source_url`, `file`) under a `docs` key, plus `kinds`. For each event the agent gets the latest
document of each kind with `published` strictly before the as-of date. Ship only material you may
redistribute (for example US-government works) and never anything returned by Epochal.

## Event sets (optional)

One scenario can hold more than one calendar. Shared keys stay at the top of `scenario.json`.
Each calendar is an overlay under `sets`. Paths are relative to the scenario folder, so a public
pack can live in a subfolder.

```json
{
  "description": "One business question.",
  "domain": "plugin",
  "default_set": "quarterly",
  "sets": {
    "quarterly": {
      "events": "quarterly/events.csv",
      "lead_days": 45,
      "public_context": "quarterly/public_context"
    },
    "meetings": {"events": "meetings/events.csv", "lead_days": 7}
  }
}
```

`epochal-pilot run <name> --set meetings` selects a calendar. `validate` checks every calendar
unless you pass `--set`. Runs record `event_set`, and `score` / `report` reload the calendar that
contains the saved event ids when an older manifest omitted it.

## Domain plugin (optional)

The core does not know the business. It gates context at T, calls a predictor, and scores.
A plugin is the code only that scenario needs: derived facts, a checklist, and how the decision
question is worded.

1. Add `plugin/__init__.py` that defines `DOMAIN`.
2. Set `"domain": "plugin"` in `scenario.json`.
3. Implement `derived_facts`, `analyse`, `forecast_without_documents`, and `state_extras`,
   and set `rules_text` and `question_spec` (`instructions`, `criteria`, `atomics`).

`--backend rules` and `--backend jev-rules` need that plugin. A scenario without one still runs
with `--backend jev`, `openai-decisions`, `gemini-decisions`, or a System Two backend.
`epochal-pilot new` scaffolds that shape. `scenarios/fed-rates/plugin` is a full plugin, and
`scenarios/future-leak` is the example with no plugin.

## Checklist

- [ ] Outcomes verified against the `source_url`, using public data only
- [ ] `epochal-pilot validate <name>` passes (no errors; fix wording warnings)
- [ ] `epochal-pilot run <name> --dry-run` passes
- [ ] `epochal-pilot run <name> --estimate` shows a reasonable request count
- [ ] Scenario `README.md` with caveats
- [ ] Loader test in `tests/test_scenarios.py`

## Live events (forecast now, score later)

Leave `outcome` blank and set `status` to `live`. `run <scenario> --mode live` forecasts only those rows
and writes `forecast.csv` (timestamped, status `pending`) instead of scores. Once the outcome is known,
fill it in and run `epochal-pilot score <that run folder>` (or `score --latest`): it marks each forecast
`resolved`, scores it with the usual stack and writes `predictions.csv`, `scores.csv` and the report.
See `scenarios/fed-rates` for a full example: two calendars, a rolling as-of date, a public pack,
and a domain plugin. See `scenarios/future-leak` for a scenario with no plugin.
