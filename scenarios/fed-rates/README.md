# fed-rates

One business scenario: where the FOMC target range for the federal funds rate goes next.
The harness around it is generic. This folder is the Fed plugin plus two calendars.
A later scenario is another folder with its own `scenario.json`, events, and optional `plugin/`.

| `--set` | Default | Question | Lead |
|---|---|---|---|
| `quarterly` | yes | Net change in the target range by quarter-end, eight buckets | About 45 days (Feb/May/Aug/Nov 15) |
| `meetings` | | That meeting's decision (hold / cut / hike) | 7 days, override with `--lead-days` |

```bash
epochal-pilot run fed-rates --context public --only fq_2022q1
epochal-pilot run fed-rates --set meetings --context public --lead-days 56 --limit 3
epochal-pilot validate fed-rates
```

`quarterly/` is the flagship answer key, the first-release pack, and the live 2026 Q4 row.
Details and caveats are in [`quarterly/README.md`](quarterly/README.md).

`meetings/` is the short-horizon control. A week before a meeting the outcome is usually
already priced, so a high score there mostly shows that the model can read expectations.
Try `--lead-days 28` or `56`. Details are in [`meetings/README.md`](meetings/README.md).

`plugin/` is Fed-only code: the hindsight checklist, the SEP-gap line, and the FOMC question
wording. The core never imports it by name. It loads whatever `scenario.json` names under
`"domain"`. Scenarios with no domain (see `future-leak`) still run; they just have no checklist.

Not investment advice.
