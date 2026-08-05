from tactics import TacticLoadout


def test_can_use_only_selected_and_unused_options():
    loadout = TacticLoadout(selected={"REFEREE", "VAR"})

    assert loadout.can_use("REFEREE") is True
    assert loadout.can_use("VAR") is True
    assert loadout.can_use("AGENT") is False
    assert loadout.can_use("INJURY") is False


def test_mark_used_prevents_reuse():
    loadout = TacticLoadout(selected={"REFEREE"})

    assert loadout.can_use("REFEREE") is True
    loadout.mark_used("REFEREE")
    assert loadout.can_use("REFEREE") is False
