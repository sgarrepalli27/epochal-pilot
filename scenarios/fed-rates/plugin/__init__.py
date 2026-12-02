"""Fed-rates domain plugin. The core loads this module; it does not import it by name.

A future scenario adds its own ``plugin/`` and points ``scenario.json`` at it. This package
owns the funds-rate checklist, the SEP-gap line, and the FOMC question wording.
"""

from __future__ import annotations

from epochal_pilot.domain import DomainAnalysis, QuestionSpec

from . import derived, questions, rules


class FedDomain:
    """One business domain: the federal funds target range. Two calendars share it."""

    rules = rules
    derived = derived
    rules_text = rules.RULES_TEXT
    question_spec = QuestionSpec(
        instructions=questions.FORECAST_INSTRUCTIONS,
        criteria=dict(questions.CHOICE_CRITERIA),
        atomics=dict(questions.ATOMIC_NOULS),
    )

    def _meetings_path(self, scenario):
        rel = (scenario.config.get("meetings_calendar") or "").strip()
        if not rel:
            return None
        path = scenario.path / rel
        return path if path.is_file() else None

    def derived_facts(self, *, event, as_of: str, pack, scenario, mode: str, context: str) -> str:
        """SEP-gap line for gated, non-blind runs. Empty when this calendar has no SEP or meetings file."""
        if mode != "gated" or context == "blind":
            return ""
        meetings = self._meetings_path(scenario)
        has_sep = pack is not None and any(d.kind == "fomc_sep" for d in pack.docs)
        if meetings is None and not has_sep:
            return ""
        return derived.build_sep_gap(
            as_of=as_of,
            target=event.event_date,
            range_at_asof=(event.extra.get("range_at_asof") or event.extra.get("range_before") or ""),
            pack=pack,
            meetings=meetings,
        ).text

    def analyse(self, *, event, as_of: str, pack, scenario, choices: list[str]) -> DomainAnalysis:
        sig = rules.analyse_event(
            ev=event,
            as_of=as_of,
            pack=pack,
            meetings_path=self._meetings_path(scenario),
            choices=choices,
        )
        return DomainAnalysis(
            state=sig.as_state(),
            rules_text=self.rules_text,
            bucket=sig.bucket,
            expected_bp=sig.expected_bp,
            forecast=rules.rules_forecast(sig, choices),
        )

    def forecast_without_documents(self, event, as_of: str, choices: list[str]):
        """Blind or empty-pack rules run: the checklist has nothing to read, so it holds."""
        from datetime import date

        sig = rules.RuleSignals(as_of=date.fromisoformat(as_of[:10]), target=event.event_date)
        sig.notes = ["blind or no pack: defaulting to no change"]
        return rules.rules_forecast(sig, choices)

    def state_extras(self, event, *, blind: bool) -> dict:
        """Fields known before T that are not documents: the current range, and meetings already scheduled."""
        del blind  # the current range and the published calendar are not retrieved documents
        out: dict = {}
        policy = (event.extra.get("range_at_asof") or event.extra.get("range_before") or "").strip()
        if policy:
            out["policy_range"] = policy
        window = (event.extra.get("meetings_in_window") or "").strip()
        if window:
            out["scheduled_meetings_before_target"] = window
        return out


DOMAIN = FedDomain()
