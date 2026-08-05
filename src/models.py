from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Card:
    id: int
    name: str
    team: str
    position: str
    attack: int
    defense: int
    speed: int
    price: float
    rarity: str = "base"


def load_cards(path: str | Path) -> list[Card]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Card(**item) for item in data]


@dataclass(frozen=True)
class Formation:
    name: str
    gk: int
    df: int
    mid: int
    fwd: int

    def slot_positions(self) -> list[str]:
        return (
            ["GK"] * self.gk
            + ["DEF"] * self.df
            + ["MID"] * self.mid
            + ["FWD"] * self.fwd
        )

    @property
    def size(self) -> int:
        return self.gk + self.df + self.mid + self.fwd


OUTFIELD_SLOTS = 10
POSITION_MIN = 1

DEFAULT_FORMATION = Formation("4-3-3", gk=1, df=4, mid=3, fwd=3)
