from __future__ import annotations

from dataclasses import dataclass, field

TACTIC_OPTIONS = ["AGENT", "INJURY", "REFEREE", "VAR"]
MAX_SELECTED = 2


@dataclass
class TacticLoadout:
    selected: set[str]
    used: set[str] = field(default_factory=set)

    def can_use(self, option: str) -> bool:
        return option in self.selected and option not in self.used

    def mark_used(self, option: str) -> None:
        self.used.add(option)
