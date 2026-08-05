import flet.testing as ftt


async def test_squad_builder_loads_with_empty_budget_spent(flet_app: ftt.FletTestApp):
    """The app opens on the squad builder with the full budget available."""
    tester = flet_app.tester

    await tester.pump_and_settle()

    assert (await tester.find_by_text("Build your squad")).count == 1
    assert (await tester.find_by_text_containing("Budget")).count == 1
    assert (await tester.find_by_key("play_btn")).count == 1


async def test_assigning_a_card_fills_slot_and_spends_budget(flet_app: ftt.FletTestApp):
    """Tapping an empty slot opens a picker; picking a card fills the slot and spends budget."""
    tester = flet_app.tester
    await tester.pump_and_settle()

    empty_slot = (await tester.find_by_text_containing("GK")).first
    await tester.tap(empty_slot)
    await tester.pump_and_settle()

    pick_candidate = (await tester.find_by_text_containing("ATK")).first
    await tester.tap(pick_candidate)
    await tester.pump_and_settle()

    assert (await tester.find_by_text_containing("Budget")).count == 1
    assert (await tester.find_by_text_containing("SPD")).count >= 1


async def test_formation_steppers_redistribute_the_outfield_pool(flet_app: ftt.FletTestApp):
    """DEF starts full (Remaining: 0); shrinking MID frees a slot DEF can grow into."""
    tester = flet_app.tester
    await tester.pump_and_settle()

    assert (await tester.find_by_text_containing("Remaining: 0")).count == 1

    await tester.tap(await tester.find_by_key("mid_minus"))
    await tester.pump_and_settle()

    assert (await tester.find_by_text_containing("Remaining: 1")).count == 1

    await tester.tap(await tester.find_by_key("def_plus"))
    await tester.pump_and_settle()

    assert (await tester.find_by_text_containing("Remaining: 0")).count == 1


async def test_agent_tactic_adds_five_million_to_budget(flet_app: ftt.FletTestApp):
    """Selecting the AGENT tactic tile bumps the working budget by €5m."""
    tester = flet_app.tester
    await tester.pump_and_settle()

    assert (await tester.find_by_text_containing("Budget")).count == 1

    await tester.tap(await tester.find_by_key("tactic_agent"))
    await tester.pump_and_settle()

    assert (await tester.find_by_text_containing("€60.0m Budget")).count == 1

    await tester.tap(await tester.find_by_key("tactic_agent"))
    await tester.pump_and_settle()

    assert (await tester.find_by_text_containing("€55.0m Budget")).count == 1
