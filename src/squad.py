from __future__ import annotations

from dataclasses import dataclass, field

from models import Card, Formation

BENCH_SIZE = 3


@dataclass
class SquadSlot:
    position: str
    card: Card | None = None


@dataclass
class Squad:
    budget: float
    formation: Formation
    starting_slots: list[SquadSlot] = field(init=False)
    bench_slots: list[SquadSlot] = field(init=False)

    def __post_init__(self) -> None:
        self.starting_slots = [SquadSlot(pos) for pos in self.formation.slot_positions()]
        self.bench_slots = [SquadSlot("ANY") for _ in range(BENCH_SIZE)]

    def all_slots(self) -> list[SquadSlot]:
        return self.starting_slots + self.bench_slots

    @property
    def spent(self) -> float:
        return sum(slot.card.price for slot in self.all_slots() if slot.card is not None)

    @property
    def remaining_budget(self) -> float:
        return self.budget - self.spent

    def assigned_ids(self) -> set[int]:
        return {slot.card.id for slot in self.all_slots() if slot.card is not None}

    def can_assign(self, slot: SquadSlot, card: Card) -> bool:
        if slot.position != "ANY" and card.position != slot.position:
            return False
        if card.id in self.assigned_ids():
            return False
        if card.price > self.remaining_budget:
            return False
        return True

    def assign(self, slot: SquadSlot, card: Card) -> bool:
        if not self.can_assign(slot, card):
            return False
        slot.card = card
        return True

    def remove(self, slot: SquadSlot) -> None:
        slot.card = None

    def set_formation(self, formation: Formation) -> None:
        old_cards = [slot.card for slot in self.starting_slots if slot.card is not None]
        self.formation = formation
        self.starting_slots = [SquadSlot(pos) for pos in formation.slot_positions()]

        remaining = list(old_cards)
        for slot in self.starting_slots:
            for card in remaining:
                if card.position == slot.position:
                    slot.card = card
                    remaining.remove(card)
                    break

    def is_ready_to_play(self) -> bool:
        all_filled = all(slot.card is not None for slot in self.starting_slots)
        return all_filled and self.remaining_budget >= 0

    def starting_xi(self) -> list[Card]:
        return [slot.card for slot in self.starting_slots if slot.card is not None]

    def bench_cards(self) -> list[Card]:
        return [slot.card for slot in self.bench_slots if slot.card is not None]
