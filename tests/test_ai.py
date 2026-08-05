from ai import (
    ai_choose_controller_move,
    ai_choose_substitution,
    ai_choose_tactics,
    ai_respond,
    ai_should_use_injury,
    ai_should_use_referee,
    ai_should_use_var,
)
from models import Card

STRONG_ATT = Card(id=1, name="A", team="T", position="FWD", attack=90, defense=20, speed=70, price=5.0)
STRONG_DEF = Card(id=2, name="B", team="T", position="DEF", attack=20, defense=95, speed=50, price=5.0)
MID = Card(id=3, name="C", team="T", position="MID", attack=50, defense=50, speed=50, price=4.0)


def test_ai_choose_controller_move_picks_the_single_highest_stat():
    card, category = ai_choose_controller_move([STRONG_ATT, STRONG_DEF, MID])

    assert card == STRONG_DEF
    assert category == "DEF"


def test_ai_respond_picks_best_card_for_forced_category():
    assert ai_respond([STRONG_ATT, STRONG_DEF, MID], "ATT") == STRONG_ATT
    assert ai_respond([STRONG_ATT, STRONG_DEF, MID], "DEF") == STRONG_DEF


def test_ai_choose_substitution_swaps_in_a_clearly_better_bench_card():
    weak_hand_card = Card(id=4, name="Weak", team="T", position="MID", attack=10, defense=10, speed=10, price=1.0)
    great_bench_card = Card(id=5, name="Great", team="T", position="MID", attack=80, defense=80, speed=80, price=9.0)

    result = ai_choose_substitution([weak_hand_card, MID], [great_bench_card])

    assert result == (weak_hand_card, great_bench_card)


def test_ai_choose_substitution_returns_none_when_bench_is_not_better():
    weak_bench_card = Card(id=6, name="Meh", team="T", position="MID", attack=5, defense=5, speed=5, price=1.0)

    result = ai_choose_substitution([STRONG_ATT, MID], [weak_bench_card])

    assert result is None


def test_ai_choose_tactics_is_deterministic_pair():
    assert ai_choose_tactics() == {"REFEREE", "INJURY"}


def test_ai_should_use_referee_only_when_narrowly_losing():
    # controller nominates ATT (value 40) -> opponent is forced into DEF;
    # opponent's best defense reply is 42, so AI is losing by 2 -> REFEREE should trigger
    opponent_hand = [Card(id=7, name="D", team="T", position="DEF", attack=10, defense=42, speed=10, price=1.0)]
    assert ai_should_use_referee(
        Card(id=8, name="E", team="T", position="MID", attack=40, defense=10, speed=10, price=1.0),
        "ATT",
        opponent_hand,
    )

    # a landslide loss shouldn't burn the tactic
    big_opponent_hand = [Card(id=9, name="F", team="T", position="DEF", attack=10, defense=99, speed=10, price=1.0)]
    assert not ai_should_use_referee(
        Card(id=10, name="G", team="T", position="MID", attack=10, defense=10, speed=10, price=1.0),
        "ATT",
        big_opponent_hand,
    )


def test_ai_should_use_injury_only_on_round_one():
    assert ai_should_use_injury(1) is True
    assert ai_should_use_injury(2) is False


def test_ai_should_use_var_only_on_a_narrow_loss():
    assert ai_should_use_var(3) is True
    assert ai_should_use_var(0) is False
    assert ai_should_use_var(20) is False
