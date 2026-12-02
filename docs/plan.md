# Plan

Track the product work. Check an item when it is done. Leave the decisions at the top in place.
Last updated: 2026-12-02.

The repo is already public: https://github.com/sgarrepalli27/epochal-pilot (Apache-2.0, 0 stars).
`main` was last pushed on 2026-11-26 and still describes the old two-scenario layout.
The generic backbone is committed on `refactor/generic-scenario-domain` (`a8586f9`). It is not on `main` yet.

## Decisions

These stay true across the items below.

- The product is the evaluation harness. `fed-rates` is the worked example. It is not a forecast to trade.
- The turning-point result stays visible in the README. Public pack, re-run 2026-12-02, `jev-rules`: n = 10, bucket accuracy 0.50, direction 0.70, mean absolute error 22.5 bp, Brier 0.726. Skill versus uniform 0.17 (95% interval −0.35 to 0.69, p = 0.55). Epochal context on 2026-11-26, same dates: bucket accuracy 0.50, direction 0.70, mean absolute error 20.0 bp, Brier 0.713, p = 0.52.
- The portal tied the public pack on those dates. Its job is coverage of documents you did not hand-curate, and the gated-versus-ungated check. Show what it added that the pack did not.
- The Fed checklist was written with 2016–2026 hindsight. It is a versioned baseline scored next to the model. Do not fit it on the history you score.
- Direction accuracy and mean absolute error sit beside exact-bucket accuracy. A 25 bp miss is not the same fact as a wild miss.
- A new scenario is a folder (`epochal-pilot new`). A checklist is an optional `plugin/`. The core stays domain-agnostic.
- Share metrics only. Do not publish Epochal cached responses, URLs, titles, snippets, or page text. `runs/` and `.epochal-pilot-cache/` stay gitignored. Use `epochal-pilot report <run> --share`.
- Score the pending 2026 Q4 live forecast after 2026-12-31. Leave it unresolved until then.
- `openai-decisions` and `gemini-decisions` are documented as mock-tested until they have been run live.

## Done on the branch, not on main

- [x] One business scenario, `fed-rates`, with calendars `quarterly` (default) and `meetings` (`--set`).
- [x] Fed checklist, SEP-gap line, and question wording live in `scenarios/fed-rates/plugin/`. The core loads `DOMAIN` by path.
- [x] `future-leak` runs with no plugin. `--backend rules` or `jev-rules` on it exits 2.
- [x] `run`, `plan`, and `validate` take `--set`. Manifests store `event_set`. `score` and `report` can recover the calendar from event ids.
- [x] Local checks on the branch: pytest 151 passed, `ruff check .` passed, `ruff format --check .` passed.

## 1. Land the backbone

- [x] Commit `refactor/generic-scenario-domain` (no keys, no `runs/`, no Epochal cache). `a8586f9`.
- [ ] Open a pull request and get CI green.
- [ ] Merge to `main`.
- [ ] Confirm the GitHub README matches the branch: one scenario, `--set meetings`, dry-run command for `fq_2022q1`.

## 2. Make the public repo match the story

- [ ] Rewrite the GitHub About text so it leads with the harness, and name Fed funds as the worked example. Suggested text: "Backtest a forecast as of a past date, so the future cannot sit in the prompt. One worked example: the Fed funds target range. Bring your own model key."
- [ ] Add topics: `llm-evaluation`, `forecasting`, `backtesting`, `fomc`.
- [x] Add one line under the README hero: this is an evaluation harness, and it is not a forecast to trade.
- [x] Say in the README that the Fed checklist is a 2016–2026 hindsight baseline scored next to the model.
- [x] Re-run the 10 `turning-point` dates with `--context public` (0 Epochal requests). Done 2026-12-02, `jev-rules` / `jev-latest`. Run folder `runs/tp-public-20261202` stays gitignored.
- [x] Run `epochal-pilot report <that run> --share`.
- [x] Add a short README box with n = 10, bucket accuracy, direction accuracy, mean absolute error, and that skill versus uniform was not significant. Commit the metrics. Do not commit the run folder.
- [x] Screenshot the calibration chart and the p(true) timeline from that public-pack report. Keep Epochal text out of the image. Saved as `docs/figures/turning-point-calibration.svg` and `docs/figures/turning-point-timeline.svg`.
- [x] On a clean machine, run the README's first command: `epochal-pilot run fed-rates --dry-run --context public --only fq_2022q1`. Passed with an empty env file and a fresh cache (defaulted to `--backend rules`).

## Later

Not part of the current pass. A second scenario waits until the scoreboard page exists, or until someone asks how to bring their own events.

- [ ] Host the `share/` folder as a page that opens on n, skill versus uniform, direction accuracy, mean absolute error, and the portal-versus-pack gap.
- [ ] Label the rules baseline as hindsight on that page.
- [ ] Keep Epochal text, URLs, and snippets off that page.
- [ ] After 2026-12-31, fill in the 2026 Q4 outcome and run `epochal-pilot score --latest`.
- [ ] Add a second business scenario only after the scoreboard page is up, or after someone asks for their own events.
