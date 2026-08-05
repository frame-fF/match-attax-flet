from __future__ import annotations

from models import Card


def ai_choose_controller_move(hand: list[Card]) -> tuple[Card, str]:
    """Pick the (card, category) combo with the single highest stat value."""
    best_card = hand[0]
    best_category = "ATT" if best_card.attack >= best_card.defense else "DEF"
    best_value = max(best_card.attack, best_card.defense)

    for card in hand[1:]:
        if card.attack > best_value:
            best_card, best_category, best_value = card, "ATT", card.attack
        if card.defense > best_value:
            best_card, best_category, best_value = card, "DEF", card.defense

    return best_card, best_category


def ai_respond(hand: list[Card], forced_category: str) -> Card:
    """Pick the card with the highest value in the forced category."""
    if forced_category == "ATT":
        return max(hand, key=lambda c: c.attack)
    return max(hand, key=lambda c: c.defense)


def ai_choose_substitution(hand: list[Card], bench: list[Card]) -> tuple[Card, Card] | None:
    """Swap in a bench card only if it clearly beats the weakest hand card."""
    if not bench or not hand:
        return None

    def rating(c: Card) -> int:
        return c.attack + c.defense + c.speed

    weakest = min(hand, key=rating)
    best_sub = max(bench, key=rating)
    if rating(best_sub) > rating(weakest):
        return weakest, best_sub
    return None


def ai_choose_tactics() -> set[str]:
    return {"REFEREE", "INJURY"}


def ai_should_use_referee(controller_card: Card, category: str, opponent_hand: list[Card]) -> bool:
    """Use REFEREE when the AI's pick is close to the opponent's best possible reply."""
    controller_value = controller_card.attack if category == "ATT" else controller_card.defense
    forced_category = "DEF" if category == "ATT" else "ATT"
    best_reply = max(
        (c.defense if forced_category == "DEF" else c.attack) for c in opponent_hand
    )
    margin = controller_value - best_reply
    return -5 <= margin < 0


def ai_should_use_injury(round_number: int) -> bool:
    return round_number == 1


def ai_should_use_var(lost_by_margin: float) -> bool:
    return 0 < lost_by_margin <= 5
