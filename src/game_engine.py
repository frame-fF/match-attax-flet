from __future__ import annotations

import random
from dataclasses import dataclass

from models import Card

Side = str  # "player" | "ai"
Category = str  # "ATT" | "DEF"


@dataclass(frozen=True)
class RoundResult:
    controller: Side
    opponent: Side
    controller_card: Card
    opponent_card: Card
    category: Category
    controller_value: float
    opponent_value: float
    outcome: Side | str  # "player", "ai", or "tie"
    tie_broken_by_combined: bool

    def describe(self) -> str:
        opp_category = "DEF" if self.category == "ATT" else "ATT"
        base = (
            f"{self.controller_card.name} ({self.category} {self.controller_value:g}) vs "
            f"{self.opponent_card.name} ({opp_category} {self.opponent_value:g})"
        )
        if self.outcome == "tie":
            suffix = " — tie, no goal (combined ratings equal)"
        else:
            winner_card = self.controller_card if self.outcome == self.controller else self.opponent_card
            suffix = f" — {winner_card.name} scores!"
            if self.tie_broken_by_combined:
                suffix += " (combined rating tiebreak)"
        return base + suffix


class GameEngine:
    def __init__(self) -> None:
        self.player_hand: list[Card] = []
        self.ai_hand: list[Card] = []
        self.player_bench: list[Card] = []
        self.ai_bench: list[Card] = []
        self.controller: Side = "player"
        self.player_score: int = 0
        self.ai_score: int = 0
        self.log: list[str] = []
        self.winner: str | None = None

    def new_match(
        self,
        player_xi: list[Card],
        player_bench: list[Card],
        ai_xi: list[Card],
        ai_bench: list[Card],
        rng: random.Random | None = None,
    ) -> None:
        rng = rng or random.Random()
        self.player_hand = list(player_xi)
        self.ai_hand = list(ai_xi)
        self.player_bench = list(player_bench)
        self.ai_bench = list(ai_bench)
        self.controller = rng.choice(["player", "ai"])
        self.player_score = 0
        self.ai_score = 0
        self.log = []
        self.winner = None

    def hand_for(self, side: Side) -> list[Card]:
        return self.player_hand if side == "player" else self.ai_hand

    def bench_for(self, side: Side) -> list[Card]:
        return self.player_bench if side == "player" else self.ai_bench

    def opponent_of(self, side: Side) -> Side:
        return "ai" if side == "player" else "player"

    def is_final_round(self) -> bool:
        return len(self.player_hand) <= 1 or len(self.ai_hand) <= 1

    def substitute(self, side: Side, out_card: Card, in_card: Card) -> bool:
        if self.winner is not None or self.is_final_round():
            return False
        hand = self.hand_for(side)
        bench = self.bench_for(side)
        if out_card not in hand or in_card not in bench:
            return False
        hand[hand.index(out_card)] = in_card
        bench.remove(in_card)
        bench.append(out_card)
        return True

    def play_round(
        self,
        controller_card: Card,
        category: Category,
        opponent_card: Card,
        referee_modifier: float = 0,
    ) -> RoundResult:
        if self.winner is not None:
            raise ValueError("match is already over")

        controller = self.controller
        opponent = self.opponent_of(controller)
        controller_hand = self.hand_for(controller)
        opponent_hand = self.hand_for(opponent)

        if controller_card not in controller_hand:
            raise ValueError("controller card is not in the controller's hand")
        if opponent_card not in opponent_hand:
            raise ValueError("opponent card is not in the opponent's hand")

        opponent_category = "DEF" if category == "ATT" else "ATT"
        controller_value = controller_card.attack if category == "ATT" else controller_card.defense
        opponent_raw = opponent_card.defense if opponent_category == "DEF" else opponent_card.attack
        opponent_value = opponent_raw - referee_modifier

        tie_broken_by_combined = False
        if controller_value > opponent_value:
            outcome: Side | str = controller
        elif opponent_value > controller_value:
            outcome = opponent
        else:
            tie_broken_by_combined = True
            controller_combined = controller_card.attack + controller_card.defense
            opponent_combined = opponent_card.attack + opponent_card.defense
            if controller_combined > opponent_combined:
                outcome = controller
            elif opponent_combined > controller_combined:
                outcome = opponent
            else:
                outcome = "tie"

        controller_hand.remove(controller_card)
        opponent_hand.remove(opponent_card)

        if outcome != "tie":
            if outcome == "player":
                self.player_score += 1
            else:
                self.ai_score += 1
            self.controller = outcome

        result = RoundResult(
            controller=controller,
            opponent=opponent,
            controller_card=controller_card,
            opponent_card=opponent_card,
            category=category,
            controller_value=controller_value,
            opponent_value=opponent_value,
            outcome=outcome,
            tie_broken_by_combined=tie_broken_by_combined,
        )
        self.log.append(result.describe())
        self._check_winner()
        return result

    def force_out(self, side: Side, target_card: Card) -> tuple[str, Card | None]:
        """INJURY tactic effect: sub in a bench card for target_card, or if
        side has no bench left, remove it outright and award the opponent a
        bonus goal. Returns ("subbed", replacement_card) or ("bonus_goal", None)."""
        hand = self.hand_for(side)
        bench = self.bench_for(side)
        if target_card not in hand:
            raise ValueError("target card is not in that side's hand")

        if bench:
            in_card = max(bench, key=lambda c: c.attack + c.defense + c.speed)
            hand[hand.index(target_card)] = in_card
            bench.remove(in_card)
            bench.append(target_card)
            return "subbed", in_card

        hand.remove(target_card)
        opponent = self.opponent_of(side)
        if opponent == "player":
            self.player_score += 1
        else:
            self.ai_score += 1
        self._check_winner()
        return "bonus_goal", None

    def revert_last_goal(self, scoring_side: Side, previous_controller: Side) -> None:
        """VAR effect: undo the goal just awarded to scoring_side and restore
        who was in control before that round, then re-check for a winner."""
        if scoring_side == "player":
            self.player_score -= 1
        else:
            self.ai_score -= 1
        self.controller = previous_controller
        self.winner = None
        self._check_winner()

    def _check_winner(self) -> None:
        if self.player_hand and self.ai_hand:
            return
        if self.player_score > self.ai_score:
            self.winner = "player"
        elif self.ai_score > self.player_score:
            self.winner = "ai"
        else:
            self.winner = "draw"
