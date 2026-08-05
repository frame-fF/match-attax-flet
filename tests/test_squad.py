from models import Card, Formation
from squad import Squad

GK = Card(id=1, name="GK1", team="T", position="GK", attack=10, defense=90, speed=50, price=3.0)
DEF1 = Card(id=2, name="DEF1", team="T", position="DEF", attack=30, defense=80, speed=55, price=4.0)
DEF2 = Card(id=3, name="DEF2", team="T", position="DEF", attack=32, defense=78, speed=60, price=5.0)
MID1 = Card(id=4, name="MID1", team="T", position="MID", attack=70, defense=60, speed=65, price=6.0)
FWD1 = Card(id=5, name="FWD1", team="T", position="FWD", attack=90, defense=30, speed=80, price=8.0)
EXPENSIVE_FWD = Card(id=6, name="Pricey", team="T", position="FWD", attack=95, defense=20, speed=85, price=100.0)

FORMATION_1_1_1_1 = Formation("1-1-1-1", gk=1, df=1, mid=1, fwd=1)


def make_squad(budget: float = 30.0) -> Squad:
    return Squad(budget=budget, formation=FORMATION_1_1_1_1)


def test_squad_starts_empty_and_not_ready():
    squad = make_squad()

    assert all(slot.card is None for slot in squad.starting_slots)
    assert squad.spent == 0
    assert squad.remaining_budget == squad.budget
    assert not squad.is_ready_to_play()


def test_assign_rejects_wrong_position():
    squad = make_squad()
    gk_slot = squad.starting_slots[0]

    assert gk_slot.position == "GK"
    assert not squad.can_assign(gk_slot, FWD1)
    assert not squad.assign(gk_slot, FWD1)
    assert gk_slot.card is None


def test_assign_rejects_over_budget():
    squad = make_squad(budget=5.0)
    fwd_slot = next(s for s in squad.starting_slots if s.position == "FWD")

    assert not squad.can_assign(fwd_slot, EXPENSIVE_FWD)
    assert not squad.assign(fwd_slot, EXPENSIVE_FWD)


def test_assign_and_remove_updates_budget():
    squad = make_squad(budget=30.0)
    fwd_slot = next(s for s in squad.starting_slots if s.position == "FWD")

    assert squad.assign(fwd_slot, FWD1)
    assert squad.spent == FWD1.price
    assert squad.remaining_budget == 30.0 - FWD1.price

    squad.remove(fwd_slot)
    assert squad.spent == 0
    assert squad.remaining_budget == 30.0


def test_cannot_assign_same_card_twice():
    squad = make_squad()
    fwd_slot = next(s for s in squad.starting_slots if s.position == "FWD")
    bench_slot = squad.bench_slots[0]

    assert squad.assign(fwd_slot, FWD1)
    assert not squad.can_assign(bench_slot, FWD1)
    assert not squad.assign(bench_slot, FWD1)


def test_is_ready_to_play_only_when_all_starting_slots_filled():
    squad = make_squad()
    slots = squad.starting_slots
    cards = [GK, DEF1, MID1, FWD1]

    for slot, card in zip(slots[:-1], cards[:-1]):
        squad.assign(slot, card)
        assert not squad.is_ready_to_play()

    squad.assign(slots[-1], cards[-1])
    assert squad.is_ready_to_play()


def test_starting_xi_returns_assigned_cards_only():
    squad = make_squad()
    gk_slot = squad.starting_slots[0]
    squad.assign(gk_slot, GK)

    assert squad.starting_xi() == [GK]


def test_set_formation_keeps_compatible_cards_and_drops_the_rest():
    squad = make_squad()
    for slot, card in zip(squad.starting_slots, [GK, DEF1, MID1, FWD1]):
        squad.assign(slot, card)

    bigger_formation = Formation("1-2-1-1", gk=1, df=2, mid=1, fwd=1)
    squad.set_formation(bigger_formation)

    assert GK in squad.starting_xi()
    assert DEF1 in squad.starting_xi()
    assert MID1 in squad.starting_xi()
    assert FWD1 in squad.starting_xi()
    assert len(squad.starting_slots) == 5

    smaller_formation = Formation("1-0-1-1", gk=1, df=0, mid=1, fwd=1)
    squad.set_formation(smaller_formation)

    remaining = squad.starting_xi()
    assert DEF1 not in remaining
    assert GK in remaining and MID1 in remaining and FWD1 in remaining
    assert squad.spent == GK.price + MID1.price + FWD1.price


def test_unusual_formation_split_assigns_and_plays_normally():
    """A free-form 5 DEF / 2 MID / 3 FWD split works the same as any other shape."""
    lopsided = Formation("5-2-3", gk=1, df=5, mid=2, fwd=3)
    squad = Squad(budget=1000.0, formation=lopsided)

    assert len(squad.starting_slots) == 11
    assert sum(1 for s in squad.starting_slots if s.position == "DEF") == 5
    assert sum(1 for s in squad.starting_slots if s.position == "MID") == 2
    assert sum(1 for s in squad.starting_slots if s.position == "FWD") == 3

    def_slots = [s for s in squad.starting_slots if s.position == "DEF"]
    assert squad.assign(def_slots[0], DEF1)
    assert squad.assign(def_slots[1], DEF2)
    assert DEF1 in squad.starting_xi()
    assert DEF2 in squad.starting_xi()


def test_bench_cards_returns_only_filled_bench_slots():
    squad = make_squad()

    assert squad.bench_cards() == []

    assert squad.assign(squad.bench_slots[0], DEF1)
    assert squad.assign(squad.bench_slots[2], MID1)

    assert squad.bench_cards() == [DEF1, MID1]
