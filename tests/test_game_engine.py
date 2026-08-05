import random

from game_engine import GameEngine
from models import Card

STRONG_ATT = Card(id=1, name="StrongAtt", team="A", position="FWD", attack=90, defense=10, speed=70, price=5.0)
WEAK = Card(id=2, name="Weak", team="B", position="DEF", attack=10, defense=20, speed=40, price=2.0)
STRONG_DEF = Card(id=3, name="StrongDef", team="B", position="DEF", attack=1, defense=99, speed=50, price=3.0)
TIE_A = Card(id=4, name="TieA", team="A", position="FWD", attack=30, defense=40, speed=55, price=3.0)
TIE_B = Card(id=5, name="TieB", team="B", position="DEF", attack=5, defense=30, speed=45, price=3.0)
DOUBLE_TIE_A = Card(id=6, name="DoubleA", team="A", position="MID", attack=40, defense=40, speed=50, price=4.0)
DOUBLE_TIE_B = Card(id=7, name="DoubleB", team="B", position="MID", attack=40, defense=40, speed=50, price=4.0)
FILLER_A = Card(id=8, name="FillerA", team="A", position="MID", attack=20, defense=20, speed=20, price=1.0)
FILLER_B = Card(id=9, name="FillerB", team="B", position="MID", attack=20, defense=20, speed=20, price=1.0)


def make_engine(
    player_hand: list[Card],
    ai_hand: list[Card],
    controller: str = "player",
    player_bench: list[Card] | None = None,
    ai_bench: list[Card] | None = None,
) -> GameEngine:
    engine = GameEngine()
    engine.player_hand = list(player_hand)
    engine.ai_hand = list(ai_hand)
    engine.player_bench = list(player_bench or [])
    engine.ai_bench = list(ai_bench or [])
    engine.controller = controller
    engine.player_score = 0
    engine.ai_score = 0
    engine.log = []
    engine.winner = None
    return engine


def test_new_match_coin_flips_controller_and_resets_state():
    cards = [
        Card(id=i, name=f"c{i}", team="T", position="MID", attack=i, defense=i, speed=i, price=1.0)
        for i in range(4)
    ]
    engine = GameEngine()
    engine.new_match(cards[:2], [], cards[2:], [], rng=random.Random(1))

    assert engine.player_hand == cards[:2]
    assert engine.ai_hand == cards[2:]
    assert engine.controller in ("player", "ai")
    assert engine.player_score == 0 and engine.ai_score == 0
    assert engine.winner is None


def test_both_cards_are_always_consumed_regardless_of_outcome():
    engine = make_engine(
        player_hand=[STRONG_ATT, FILLER_A],
        ai_hand=[WEAK, FILLER_B],
        controller="player",
    )

    engine.play_round(STRONG_ATT, "ATT", WEAK)

    assert STRONG_ATT not in engine.player_hand
    assert WEAK not in engine.ai_hand
    assert len(engine.player_hand) == 1
    assert len(engine.ai_hand) == 1


def test_higher_stat_wins_scores_a_goal_and_takes_control():
    engine = make_engine(
        player_hand=[STRONG_ATT, FILLER_A],
        ai_hand=[WEAK, FILLER_B],
        controller="player",
    )

    result = engine.play_round(STRONG_ATT, "ATT", WEAK)

    assert result.outcome == "player"
    assert engine.player_score == 1
    assert engine.ai_score == 0
    assert engine.controller == "player"


def test_opponent_can_win_if_their_forced_stat_is_higher():
    engine = make_engine(
        player_hand=[WEAK, FILLER_A],
        ai_hand=[STRONG_DEF, FILLER_B],
        controller="player",
    )

    result = engine.play_round(WEAK, "ATT", STRONG_DEF)

    assert result.outcome == "ai"
    assert engine.ai_score == 1
    assert engine.controller == "ai"


def test_tie_resolved_by_combined_rating():
    result_engine = make_engine(player_hand=[TIE_A], ai_hand=[TIE_B], controller="player")

    result = result_engine.play_round(TIE_A, "ATT", TIE_B)

    assert result.controller_value == result.opponent_value == 30
    assert result.tie_broken_by_combined is True
    assert result.outcome == "player"  # TIE_A combined (70) > TIE_B combined (35)


def test_double_tie_scores_nothing_and_keeps_controller():
    engine = make_engine(
        player_hand=[DOUBLE_TIE_A, FILLER_A],
        ai_hand=[DOUBLE_TIE_B, FILLER_B],
        controller="ai",
    )

    result = engine.play_round(DOUBLE_TIE_B, "ATT", DOUBLE_TIE_A)

    assert result.outcome == "tie"
    assert engine.player_score == 0
    assert engine.ai_score == 0
    assert engine.controller == "ai"  # unchanged
    assert DOUBLE_TIE_A not in engine.player_hand
    assert DOUBLE_TIE_B not in engine.ai_hand


def test_referee_modifier_reduces_opponent_value():
    engine = make_engine(player_hand=[TIE_A], ai_hand=[TIE_B], controller="player")

    result = engine.play_round(TIE_A, "ATT", TIE_B, referee_modifier=5)

    assert result.opponent_value == 25
    assert result.outcome == "player"
    assert result.tie_broken_by_combined is False


def test_winner_decided_by_score_when_hands_empty():
    engine = make_engine(player_hand=[STRONG_ATT], ai_hand=[WEAK], controller="player")

    engine.play_round(STRONG_ATT, "ATT", WEAK)

    assert engine.is_final_round() or not engine.player_hand
    assert engine.winner == "player"


def test_draw_when_scores_equal_at_the_end():
    engine = make_engine(player_hand=[DOUBLE_TIE_A], ai_hand=[DOUBLE_TIE_B], controller="player")

    engine.play_round(DOUBLE_TIE_A, "ATT", DOUBLE_TIE_B)

    assert engine.winner == "draw"


def test_is_final_round_true_with_one_card_left_each_side():
    engine = make_engine(player_hand=[STRONG_ATT], ai_hand=[WEAK], controller="player")
    assert engine.is_final_round() is True

    engine2 = make_engine(player_hand=[STRONG_ATT, FILLER_A], ai_hand=[WEAK, FILLER_B], controller="player")
    assert engine2.is_final_round() is False


def test_substitute_swaps_hand_and_bench_and_is_blocked_in_final_round():
    bench_card = Card(id=10, name="Sub", team="A", position="MID", attack=5, defense=5, speed=5, price=1.0)
    engine = make_engine(
        player_hand=[STRONG_ATT, FILLER_A],
        ai_hand=[WEAK, FILLER_B],
        controller="player",
        player_bench=[bench_card],
    )

    assert engine.substitute("player", STRONG_ATT, bench_card) is True
    assert STRONG_ATT not in engine.player_hand
    assert bench_card in engine.player_hand
    assert STRONG_ATT in engine.player_bench

    # now down to the final round (one card each) — subs should be blocked
    engine.play_round(bench_card, "ATT", WEAK)
    assert engine.is_final_round()
    another_bench = Card(id=11, name="Sub2", team="A", position="MID", attack=1, defense=1, speed=1, price=1.0)
    engine.player_bench.append(another_bench)
    assert engine.substitute("player", FILLER_A, another_bench) is False


def test_force_out_subs_in_best_bench_card_when_available():
    weak_bench = Card(id=12, name="WeakSub", team="B", position="DEF", attack=5, defense=5, speed=5, price=1.0)
    strong_bench = Card(id=13, name="StrongSub", team="B", position="DEF", attack=50, defense=50, speed=50, price=6.0)
    engine = make_engine(
        player_hand=[STRONG_ATT],
        ai_hand=[WEAK, FILLER_B],
        controller="player",
        ai_bench=[weak_bench, strong_bench],
    )

    outcome, replacement = engine.force_out("ai", WEAK)

    assert outcome == "subbed"
    assert replacement == strong_bench
    assert WEAK not in engine.ai_hand
    assert strong_bench in engine.ai_hand
    assert WEAK in engine.ai_bench


def test_force_out_with_no_bench_removes_card_and_awards_bonus_goal():
    engine = make_engine(
        player_hand=[STRONG_ATT],
        ai_hand=[WEAK],
        controller="player",
        ai_bench=[],
    )

    outcome, replacement = engine.force_out("ai", WEAK)

    assert outcome == "bonus_goal"
    assert replacement is None
    assert WEAK not in engine.ai_hand
    assert engine.player_score == 1
    assert engine.winner == "player"  # ai_hand is now empty too


def test_revert_last_goal_undoes_score_and_restores_controller():
    engine = make_engine(player_hand=[STRONG_ATT, FILLER_A], ai_hand=[WEAK, FILLER_B], controller="player")

    result = engine.play_round(STRONG_ATT, "ATT", WEAK)
    assert result.outcome == "player"
    assert engine.player_score == 1
    assert engine.controller == "player"

    engine.revert_last_goal("player", previous_controller="ai")

    assert engine.player_score == 0
    assert engine.controller == "ai"
    assert engine.winner is None


def test_play_round_after_match_over_raises():
    engine = make_engine(player_hand=[STRONG_ATT], ai_hand=[WEAK], controller="player")
    engine.play_round(STRONG_ATT, "ATT", WEAK)

    try:
        engine.play_round(STRONG_ATT, "ATT", WEAK)
        assert False, "expected ValueError"
    except ValueError:
        pass
