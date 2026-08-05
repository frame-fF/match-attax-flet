from __future__ import annotations

from models import Card, Formation


def _rating(card: Card) -> int:
    return card.attack + card.defense + card.speed


def build_ai_squad(pool: list[Card], formation: Formation, budget: float) -> list[Card]:
    """Greedily fills each position with the best-rated card it can afford,
    reserving a fair per-slot share of the remaining budget so early picks
    don't starve later mandatory positions."""
    squad: list[Card] = []
    taken_ids: set[int] = set()
    positions = formation.slot_positions()
    remaining_budget = budget

    for slots_left, position in zip(range(len(positions), 0, -1), positions):
        candidates = sorted(
            (c for c in pool if c.position == position and c.id not in taken_ids),
            key=_rating,
            reverse=True,
        )
        if not candidates:
            continue

        share = remaining_budget / slots_left
        affordable = [c for c in candidates if c.price <= share]
        pick = affordable[0] if affordable else min(candidates, key=lambda c: c.price)

        squad.append(pick)
        taken_ids.add(pick.id)
        remaining_budget -= pick.price

    return squad


def build_ai_bench(pool: list[Card], xi: list[Card], bench_size: int = 3) -> list[Card]:
    """Fills the AI's bench with the best-rated remaining cards not already
    in its starting XI. Not budget-constrained — the bench only matters for
    in-match substitutions, not squad valuation."""
    taken_ids = {c.id for c in xi}
    candidates = sorted(
        (c for c in pool if c.id not in taken_ids),
        key=_rating,
        reverse=True,
    )
    return candidates[:bench_size]
