"""Scenario domain plugins.

The core scores any scenario: events, as-of context, a predictor, a report. A domain plugin is
optional code that lives in the scenario folder and adds things only that business knows:
derived facts, a checklist, and the wording of the decision question. ``future-leak`` has no
plugin. ``fed-rates`` does. The next scenario adds ``plugin/`` and sets ``"domain": "plugin"``.
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


@dataclass(frozen=True)
class QuestionSpec:
    """How a System One predictor should ask this scenario's question. Empty criteria fall back to the option text."""

    instructions: str
    criteria: dict[str, str] = field(default_factory=dict)
    atomics: dict[str, str] = field(default_factory=dict)


GENERIC_INSTRUCTIONS = (
    "Based only on the state, which option answers the question? Do not use knowledge of events after the as-of date."
)


def generic_spec(choices: list[str]) -> QuestionSpec:
    """Used when a scenario has no domain plugin. No business rules, no extra yes/no questions."""
    return QuestionSpec(instructions=GENERIC_INSTRUCTIONS, criteria={c: c for c in choices})


@dataclass
class DomainAnalysis:
    """What a domain computed from documents published strictly before T."""

    state: dict
    rules_text: str
    bucket: str | None = None
    expected_bp: float | None = None
    forecast: Any = None


class ScenarioDomain(Protocol):
    """Implemented by ``scenarios/<name>/plugin``. The core calls these and does not know the business."""

    rules_text: str
    question_spec: QuestionSpec

    def derived_facts(self, *, event, as_of: str, pack, scenario, mode: str, context: str) -> str: ...

    def analyse(self, *, event, as_of: str, pack, scenario, choices: list[str]) -> DomainAnalysis: ...

    def forecast_without_documents(self, event, as_of: str, choices: list[str]): ...

    def state_extras(self, event, *, blind: bool) -> dict: ...


def load_domain(scenario_path: Path, spec: str | None):
    """Load ``scenarios/<name>/<spec>/`` as a package and return its ``DOMAIN`` object. ``None`` if unset."""
    if not spec:
        return None
    plugin_dir = (Path(scenario_path) / spec).resolve()
    init = plugin_dir / "__init__.py"
    if not init.is_file():
        raise FileNotFoundError(
            f"{scenario_path.name}: domain {spec!r} has no {init.name}. Add a plugin package, or remove the domain key."
        )
    module_name = f"epilot_domain_{Path(scenario_path).name.replace('-', '_')}"
    if module_name in sys.modules and getattr(sys.modules[module_name], "__file__", None) == str(init):
        module = sys.modules[module_name]
    else:
        loaded = importlib.util.spec_from_file_location(module_name, init, submodule_search_locations=[str(plugin_dir)])
        if loaded is None or loaded.loader is None:
            raise ImportError(f"cannot load domain plugin {init}")
        module = importlib.util.module_from_spec(loaded)
        sys.modules[module_name] = module
        loaded.loader.exec_module(module)
    domain = getattr(module, "DOMAIN", None)
    if domain is None:
        raise ImportError(f"{init}: a domain plugin must define DOMAIN")
    return domain
