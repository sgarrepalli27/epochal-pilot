"""Scenarios: ``scenarios/<name>/`` with scenario.json, events, prompts, and an optional domain plugin."""

from __future__ import annotations

import csv
import hashlib
import json
import random
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from string import Template

from epochal_pilot.domain import load_domain

LETTERS = "ABCDEFGH"
REQUIRED_COLUMNS = {"id", "event_date", "question", "outcome", "source_url"}


@dataclass
class Event:
    id: str
    event_date: date
    question: str
    choices: list[str]
    outcome: str
    source_url: str
    search_query: str = ""
    category: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def resolved(self) -> bool:
        """False for a live (not yet known) outcome: forecast it now, score it later."""
        return bool(self.outcome)

    @property
    def fixed_as_of(self) -> date | None:
        """An ``as_of`` column pins the as-of date (rolling calendars); it then ignores ``lead_days``."""
        v = (self.extra.get("as_of") or "").strip()
        return date.fromisoformat(v[:10]) if v else None

    @property
    def tags(self) -> list[str]:
        return [t.strip() for t in (self.extra.get("tags") or "").split("|") if t.strip()]

    def as_of(self, lead_days: int) -> str:
        """Accept-Datetime value: midnight UTC on the fixed as-of date, else ``lead_days`` before the event."""
        d = self.fixed_as_of or (self.event_date - timedelta(days=lead_days))
        return d.isoformat() + "T00:00:00Z"

    def ordered_choices(self, shuffle: bool, seed: int) -> list[str]:
        """Choice order shown to the model. Seeded per event, so runs are reproducible."""
        if not shuffle:
            return list(self.choices)
        h = int(hashlib.sha256(f"{seed}:{self.id}".encode()).hexdigest()[:16], 16)
        order = list(self.choices)
        random.Random(h).shuffle(order)
        return order


@dataclass
class Scenario:
    name: str
    path: Path
    description: str
    events: list[Event]
    lead_days: int = 7
    modes: list[str] = field(default_factory=lambda: ["gated"])
    shuffle: bool = True
    baselines: dict = field(default_factory=dict)
    num_results: int = 10
    max_fetches: int = 2
    templates: dict[str, Template] = field(default_factory=dict)
    categories: list[str] = field(default_factory=list)
    published_after_days: int | None = 30
    domains: list[str] = field(default_factory=list)
    exclude_domains: list[str] = field(default_factory=list)
    public_context: str | None = None  # folder name of a shipped public-domain context pack
    events_file: Path | None = None
    prompt_files: dict[str, Path] = field(default_factory=dict)
    config: dict = field(default_factory=dict)
    context_chars_per_doc: int = 3000
    event_set: str | None = None
    available_sets: list[str] = field(default_factory=list)
    domain: object | None = None

    def template(self, mode: str) -> Template:
        return self.templates[mode]


def discover(scenarios_dir: Path) -> list[str]:
    return sorted(p.name for p in Path(scenarios_dir).iterdir() if (p / "scenario.json").is_file())


def scenario_sets(cfg: dict) -> list[str]:
    """Calendar names declared by a scenario. Empty when the scenario has a single event file."""
    sets = cfg.get("sets") or {}
    if not isinstance(sets, dict) or not sets:
        return []
    default = cfg.get("default_set")
    names = list(sets)
    if default in names:
        names.remove(default)
        return [default, *names]
    return names


def load_scenario(scenarios_dir: Path, name: str, event_set: str | None = None) -> Scenario:
    root = Path(scenarios_dir) / name
    cfg_path = root / "scenario.json"
    if not cfg_path.is_file():
        avail = ", ".join(discover(scenarios_dir)) if Path(scenarios_dir).is_dir() else "none"
        raise FileNotFoundError(f"unknown scenario '{name}' in {scenarios_dir} (available: {avail})")
    raw = json.loads(cfg_path.read_text(encoding="utf-8"))
    sets = scenario_sets(raw)
    chosen = event_set
    if sets:
        chosen = chosen or raw.get("default_set") or sets[0]
        if chosen not in raw["sets"]:
            raise FileNotFoundError(
                f"scenario '{name}' has no set '{chosen}' (available: {', '.join(sets)}). Pass --set."
            )
        cfg = {k: v for k, v in raw.items() if k not in {"sets", "default_set"}}
        cfg.update(raw["sets"][chosen])
    else:
        if event_set:
            raise FileNotFoundError(f"scenario '{name}' has no event sets (it is a single calendar).")
        cfg = raw
        chosen = None
    default_choices = cfg.get("choices")
    events_file = root / cfg.get("events", "events.csv")
    events = load_events(events_file, default_choices)
    modes = cfg.get("modes", ["gated"])
    templates, prompt_files = {}, {}
    for mode in sorted(set(modes) | set(cfg.get("prompts", {}))):
        tpl = root / cfg.get("prompts", {}).get(mode, f"prompt_{mode}.md")
        if tpl.is_file():
            templates[mode] = Template(tpl.read_text(encoding="utf-8"))
            prompt_files[mode] = tpl
        elif mode in modes:
            raise FileNotFoundError(f"{name}: prompt for mode '{mode}' not found ({tpl.name})")
    pad = cfg.get("published_after_days", 30)
    domain = load_domain(root, cfg.get("domain"))
    return Scenario(
        name=name,
        path=root,
        description=cfg.get("description", ""),
        events=events,
        lead_days=int(cfg.get("lead_days", 7)),
        modes=modes,
        shuffle=bool(cfg.get("shuffle", True)),
        baselines=cfg.get("baselines", {}),
        num_results=int(cfg.get("num_results", 10)),
        max_fetches=int(cfg.get("max_fetches", 2)),
        templates=templates,
        categories=list(cfg.get("categories") or []),
        published_after_days=None if pad is None else int(pad),
        domains=list(cfg.get("domains") or []),
        exclude_domains=list(cfg.get("exclude_domains") or []),
        public_context=cfg.get("public_context"),
        events_file=events_file,
        prompt_files=prompt_files,
        config=cfg,
        context_chars_per_doc=int(cfg.get("context_chars_per_doc", 3000)),
        event_set=chosen,
        available_sets=sets,
        domain=domain,
    )


def load_scenario_covering(
    scenarios_dir: Path, name: str, event_ids: list[str] | None = None, event_set: str | None = None
) -> Scenario:
    """Load a scenario, switching calendar when an older run's events live on a non-default set."""
    sc = load_scenario(scenarios_dir, name, event_set=event_set)
    if event_set or not event_ids or not sc.available_sets:
        return sc
    known = {e.id for e in sc.events}
    if any(i in known for i in event_ids):
        return sc
    for name_set in sc.available_sets:
        if name_set == sc.event_set:
            continue
        alt = load_scenario(scenarios_dir, name, event_set=name_set)
        if any(i in {e.id for e in alt.events} for i in event_ids):
            return alt
    return sc


def load_events(path: Path, default_choices: list[str] | None = None) -> list[Event]:
    events: list[Event] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path}: missing columns {sorted(missing)}")
        for row in reader:
            choices = row["choices"].split("|") if row.get("choices") else list(default_choices or [])
            if not 2 <= len(choices) <= len(LETTERS):
                raise ValueError(f"{row['id']}: need 2-{len(LETTERS)} choices")
            live = (row.get("status") or "").strip().lower() == "live"
            if not row["outcome"] and not live:
                raise ValueError(f"{row['id']}: empty outcome (only rows with status=live may leave it blank)")
            if row["outcome"] and row["outcome"] not in choices:
                raise ValueError(f"{row['id']}: outcome {row['outcome']!r} not among choices")
            known = REQUIRED_COLUMNS | {"choices", "search_query", "category"}
            events.append(
                Event(
                    id=row["id"],
                    event_date=date.fromisoformat(row["event_date"]),
                    question=row["question"],
                    choices=choices,
                    outcome=row["outcome"],
                    source_url=row["source_url"],
                    search_query=row.get("search_query") or row["question"],
                    category=row.get("category", ""),
                    extra={k: v for k, v in row.items() if k not in known},
                )
            )
    ids = [e.id for e in events]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path}: duplicate event ids")
    return events
