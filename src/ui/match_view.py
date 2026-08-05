from __future__ import annotations

import asyncio
import functools
import random
from typing import Callable

import flet as ft

from ai import (
    ai_choose_controller_move,
    ai_choose_substitution,
    ai_respond,
    ai_should_use_injury,
    ai_should_use_referee,
    ai_should_use_var,
)
from game_engine import GameEngine, RoundResult
from models import Card, Formation
from tactics import TacticLoadout
from ui.card_view import CARD_HEIGHT, CARD_WIDTH, card_control

AI_ROW_ORDER = ["GK", "DEF", "MID", "FWD"]
PLAYER_ROW_ORDER = ["FWD", "MID", "DEF", "GK"]
REFEREE_PENALTY = 5


def _out_tile(key: str) -> ft.Container:
    return ft.Container(
        key=key,
        width=CARD_WIDTH,
        height=CARD_HEIGHT,
        padding=8,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=10,
        alignment=ft.Alignment.CENTER,
        content=ft.Text("OUT", size=12, color=ft.Colors.OUTLINE, weight=ft.FontWeight.BOLD),
    )


def build_match_view(
    page: ft.Page,
    player_xi: list[Card],
    player_bench: list[Card],
    player_tactic_selection: set[str],
    player_formation: Formation,
    ai_xi: list[Card],
    ai_bench: list[Card],
    ai_tactic_selection: set[str],
    ai_formation: Formation,
    on_back: Callable[[], None],
) -> ft.Control:
    engine = GameEngine()
    total_rounds = len(player_xi)
    pending_ai_move: tuple[Card, str, float] | None = None
    referee_armed = False
    busy = False
    player_tactics = TacticLoadout(selected=set(player_tactic_selection))
    ai_tactics = TacticLoadout(selected=set(ai_tactic_selection))
    player_layout: list[dict] = []
    ai_layout: list[dict] = []

    score_text = ft.Text(size=20, weight=ft.FontWeight.BOLD)
    round_text = ft.Text(size=12)
    status_text = ft.Text(size=16, weight=ft.FontWeight.BOLD)
    result_text = ft.Text(size=13, italic=True)
    play_area = ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=24, height=170)
    ai_pitch_column = ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
    player_pitch_column = ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
    log_view = ft.ListView(height=110, spacing=2)

    substitute_button = ft.Button(key="substitute_btn", content="Substitute", on_click=lambda e: _open_substitute_dialog())
    injury_button = ft.Button(key="injury_btn", content="Use INJURY", on_click=lambda e: _open_injury_dialog())
    referee_button = ft.Button(key="referee_btn", content="Use REFEREE", on_click=lambda e: _arm_referee())
    rematch_button = ft.Button(key="rematch", content="Rematch", on_click=lambda e: page.run_task(start_match))
    back_button = ft.Button(key="back_to_squad", content="Back to squad", on_click=lambda e: on_back())

    def _find_layout(layout: list[dict], card: Card) -> dict | None:
        for entry in layout:
            if entry["card"].id == card.id:
                return entry
        return None

    def _sync_layout(side: str, out_card: Card, in_card: Card) -> None:
        layout = player_layout if side == "player" else ai_layout
        entry = _find_layout(layout, out_card)
        if entry is not None:
            entry["card"] = in_card

    def _card_tile(card: Card, side: str, index: int) -> ft.Control:
        in_play_ids = {c.id for c in (engine.player_hand if side == "player" else engine.ai_hand)}
        key = f"{side}-slot-{index}"
        if card.id not in in_play_ids:
            return _out_tile(key)
        on_click = functools.partial(on_player_card_click, card=card) if side == "player" else None
        return card_control(card, on_click=on_click, key=key)

    def _pitch_rows(layout: list[dict], side: str, order: list[str]) -> list[ft.Row]:
        rows = []
        for position in order:
            entries = [(i, e["card"]) for i, e in enumerate(layout) if e["position"] == position]
            if not entries:
                continue
            rows.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=8,
                    controls=[_card_tile(c, side, i) for i, c in entries],
                )
            )
        return rows

    def refresh() -> None:
        ai_pitch_column.controls = _pitch_rows(ai_layout, "ai", AI_ROW_ORDER)
        player_pitch_column.controls = _pitch_rows(player_layout, "player", PLAYER_ROW_ORDER)
        log_view.controls = [ft.Text(line, size=12) for line in reversed(engine.log[-20:])]
        score_text.value = f"You {engine.player_score} — {engine.ai_score} AI"
        rounds_played = total_rounds - len(engine.player_hand)
        round_text.value = f"Round {min(rounds_played + 1, total_rounds)} / {total_rounds}"

        is_players_turn = engine.controller == "player" and pending_ai_move is None
        substitute_button.disabled = not (
            is_players_turn and engine.player_bench and not engine.is_final_round() and engine.winner is None
        )
        injury_button.disabled = not (
            is_players_turn and player_tactics.can_use("INJURY") and not engine.is_final_round() and engine.winner is None
        )
        referee_button.disabled = not (
            is_players_turn and player_tactics.can_use("REFEREE") and not engine.is_final_round() and engine.winner is None
        )
        referee_button.content = "REFEREE armed!" if referee_armed else "Use REFEREE"

        if engine.winner is not None:
            if engine.winner == "draw":
                status_text.value = "Full time — it's a draw!"
            elif engine.winner == "player":
                status_text.value = "Full time — you win! 🎉"
            else:
                status_text.value = "Full time — AI wins!"
        elif pending_ai_move is not None:
            status_text.value = "Pick a card to respond"
        elif engine.controller == "player":
            status_text.value = "Your turn — pick a card, or use a tactic first"
        else:
            status_text.value = "AI is deciding..."

        page.update()

    def show_round(result: RoundResult) -> None:
        play_area.controls = [
            card_control(result.controller_card),
            ft.Icon(ft.Icons.COMPARE_ARROWS, size=32),
            card_control(result.opponent_card),
        ]
        result_text.value = result.describe()

    def _open_substitute_dialog() -> None:
        def pick_out(out_card: Card) -> Callable[[ft.ControlEvent], None]:
            def handler(e: ft.ControlEvent) -> None:
                page.pop_dialog()
                _open_substitute_in_dialog(out_card)

            return handler

        options = [
            card_control(c, on_click=pick_out(c), key=f"sub-out-{c.id}") for c in engine.player_hand
        ]
        dialog = ft.AlertDialog(
            key="substitute_out_dialog",
            title=ft.Text("Choose a player to bench"),
            content=ft.Container(
                width=380,
                height=420,
                content=ft.Row(wrap=True, spacing=8, run_spacing=8, controls=options),
            ),
            actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog())],
            scrollable=True,
        )
        page.show_dialog(dialog)

    def _open_substitute_in_dialog(out_card: Card) -> None:
        def pick_in(in_card: Card) -> Callable[[ft.ControlEvent], None]:
            def handler(e: ft.ControlEvent) -> None:
                page.pop_dialog()
                if engine.substitute("player", out_card, in_card):
                    _sync_layout("player", out_card, in_card)
                    engine.log.append(f"You bring on {in_card.name} for {out_card.name}")
                refresh()

            return handler

        options = [
            card_control(c, on_click=pick_in(c), key=f"sub-in-{c.id}") for c in engine.player_bench
        ]
        dialog = ft.AlertDialog(
            key="substitute_in_dialog",
            title=ft.Text(f"Bring on for {out_card.name}"),
            content=ft.Container(
                width=380,
                height=250,
                content=ft.Row(wrap=True, spacing=8, run_spacing=8, controls=options),
            ),
            actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog())],
            scrollable=True,
        )
        page.show_dialog(dialog)

    def _open_injury_dialog() -> None:
        def pick_target(target: Card) -> Callable[[ft.ControlEvent], None]:
            def handler(e: ft.ControlEvent) -> None:
                page.pop_dialog()
                outcome, replacement = engine.force_out("ai", target)
                player_tactics.mark_used("INJURY")
                if outcome == "subbed" and replacement is not None:
                    _sync_layout("ai", target, replacement)
                    engine.log.append(f"You use INJURY on {target.name} — AI subs a replacement on")
                else:
                    engine.log.append(f"You use INJURY on {target.name} — no sub available, bonus goal!")
                refresh()

            return handler

        options = [
            card_control(c, on_click=pick_target(c), key=f"injury-{c.id}") for c in engine.ai_hand
        ]
        dialog = ft.AlertDialog(
            key="injury_dialog",
            title=ft.Text("INJURY — target an AI player"),
            content=ft.Container(
                width=380,
                height=420,
                content=ft.Row(wrap=True, spacing=8, run_spacing=8, controls=options),
            ),
            actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog())],
            scrollable=True,
        )
        page.show_dialog(dialog)

    def _arm_referee() -> None:
        nonlocal referee_armed
        referee_armed = True
        refresh()

    async def on_player_card_click(e: ft.ControlEvent, card: Card) -> None:
        nonlocal pending_ai_move, busy, referee_armed
        if engine.winner is not None or busy:
            return

        busy = True
        try:
            if pending_ai_move is not None:
                ai_card, ai_category, ai_referee_mod = pending_ai_move
                previous_controller = engine.controller
                pending_ai_move = None
                result = engine.play_round(ai_card, ai_category, card, referee_modifier=ai_referee_mod)
                await _after_round(result, previous_controller)
            elif engine.controller == "player":
                await _choose_category_then_resolve(card)
        finally:
            busy = False

    async def _choose_category_then_resolve(card: Card) -> None:
        nonlocal referee_armed
        chosen: dict = {}
        done = asyncio.Event()

        def choose(category: str) -> Callable[[ft.ControlEvent], None]:
            def handler(e: ft.ControlEvent) -> None:
                chosen["category"] = category
                page.pop_dialog()
                done.set()

            return handler

        dialog = ft.AlertDialog(
            key="category_dialog",
            title=ft.Text(f"Play {card.name}"),
            content=ft.Text("Nominate ATTACK or DEFENCE for this head-to-head."),
            actions=[
                ft.TextButton(f"Attack ({card.attack})", key="choose_attack", on_click=choose("ATT")),
                ft.TextButton(f"Defence ({card.defense})", key="choose_defence", on_click=choose("DEF")),
                ft.TextButton("Cancel", on_click=lambda e: (page.pop_dialog(), done.set())),
            ],
        )
        page.show_dialog(dialog)
        await done.wait()

        category = chosen.get("category")
        if category is None:
            return

        forced_category = "DEF" if category == "ATT" else "ATT"
        opponent_card = ai_respond(engine.ai_hand, forced_category)
        referee_modifier = REFEREE_PENALTY if referee_armed else 0
        if referee_armed:
            player_tactics.mark_used("REFEREE")
            referee_armed = False

        previous_controller = engine.controller
        result = engine.play_round(card, category, opponent_card, referee_modifier=referee_modifier)
        await _after_round(result, previous_controller)

    async def _after_round(result: RoundResult, previous_controller: str) -> None:
        show_round(result)
        refresh()

        if result.outcome != "tie":
            winner_side = result.outcome
            loser_side = engine.opponent_of(winner_side)
            margin = abs(result.controller_value - result.opponent_value)

            if loser_side == "ai" and ai_tactics.can_use("VAR") and ai_should_use_var(margin):
                ai_tactics.mark_used("VAR")
                success = random.random() < 0.5
                engine.log.append(
                    "AI challenges with VAR... " + ("Goal disallowed!" if success else "Goal stands.")
                )
                if success:
                    engine.revert_last_goal(winner_side, previous_controller)
                refresh()
            elif loser_side == "player" and player_tactics.can_use("VAR") and engine.winner is None:
                await _offer_var_challenge(winner_side, previous_controller)

        if engine.winner is not None:
            refresh()
            return

        if engine.controller == "ai":
            await start_ai_controller_turn()
        else:
            refresh()

    async def _offer_var_challenge(winner_side: str, previous_controller: str) -> None:
        choice: dict = {"challenge": False}
        done = asyncio.Event()

        def respond(challenge: bool) -> Callable[[ft.ControlEvent], None]:
            def handler(e: ft.ControlEvent) -> None:
                choice["challenge"] = challenge
                page.pop_dialog()
                done.set()

            return handler

        dialog = ft.AlertDialog(
            key="var_dialog",
            title=ft.Text("VAR available"),
            content=ft.Text("That round just went against you. Challenge it with VAR?"),
            actions=[
                ft.TextButton("Challenge", key="var_challenge", on_click=respond(True)),
                ft.TextButton("Let it stand", on_click=respond(False)),
            ],
        )
        page.show_dialog(dialog)
        await done.wait()

        if choice["challenge"]:
            player_tactics.mark_used("VAR")
            success = random.random() < 0.5
            engine.log.append(
                "You challenge with VAR... " + ("Goal disallowed!" if success else "Goal stands.")
            )
            if success:
                engine.revert_last_goal(winner_side, previous_controller)
            refresh()

    async def start_ai_controller_turn() -> None:
        nonlocal pending_ai_move
        status_text.value = "AI is deciding..."
        page.update()
        await asyncio.sleep(0.4)

        rounds_played = total_rounds - len(engine.ai_hand)
        if (
            ai_tactics.can_use("INJURY")
            and ai_should_use_injury(rounds_played + 1)
            and engine.player_hand
            and not engine.is_final_round()
        ):
            target = max(engine.player_hand, key=lambda c: c.attack + c.defense)
            outcome, replacement = engine.force_out("player", target)
            ai_tactics.mark_used("INJURY")
            if outcome == "subbed" and replacement is not None:
                _sync_layout("player", target, replacement)
                engine.log.append(f"AI uses INJURY on {target.name} — you sub a replacement on")
            else:
                engine.log.append(f"AI uses INJURY on {target.name} — no sub available, bonus goal for AI!")
            refresh()
            await asyncio.sleep(0.3)
            if engine.winner is not None:
                return

        substitution = ai_choose_substitution(engine.ai_hand, engine.ai_bench)
        if substitution and not engine.is_final_round():
            out_card, in_card = substitution
            if engine.substitute("ai", out_card, in_card):
                _sync_layout("ai", out_card, in_card)
                engine.log.append(f"AI brings on {in_card.name} for {out_card.name}")

        card, category = ai_choose_controller_move(engine.ai_hand)
        referee_mod = 0.0
        if ai_tactics.can_use("REFEREE") and ai_should_use_referee(card, category, engine.player_hand):
            referee_mod = REFEREE_PENALTY
            ai_tactics.mark_used("REFEREE")
            engine.log.append("AI uses REFEREE tactic (-5 to your card)")

        pending_ai_move = (card, category, referee_mod)
        forced_category = "DEF" if category == "ATT" else "ATT"
        play_area.controls = [
            card_control(card),
            ft.Icon(ft.Icons.COMPARE_ARROWS, size=32),
            ft.Container(width=CARD_WIDTH, height=CARD_HEIGHT),
        ]
        result_text.value = f"AI controls with {card.name} ({category}). Pick a card to respond with {forced_category}!"
        refresh()

    async def start_match() -> None:
        nonlocal pending_ai_move, busy, referee_armed, player_tactics, ai_tactics, player_layout, ai_layout
        engine.new_match(player_xi, player_bench, ai_xi, ai_bench)
        pending_ai_move = None
        busy = False
        referee_armed = False
        player_tactics = TacticLoadout(selected=set(player_tactic_selection))
        ai_tactics = TacticLoadout(selected=set(ai_tactic_selection))
        player_layout = [
            {"position": p, "card": c} for p, c in zip(player_formation.slot_positions(), player_xi)
        ]
        ai_layout = [{"position": p, "card": c} for p, c in zip(ai_formation.slot_positions(), ai_xi)]
        play_area.controls = []
        result_text.value = ""
        refresh()

        if engine.controller == "ai":
            await start_ai_controller_turn()

    view = ft.SafeArea(
        expand=True,
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text("Match Attax", size=24, weight=ft.FontWeight.BOLD),
                score_text,
                round_text,
                status_text,
                ft.Container(
                    bgcolor=ft.Colors.GREEN_900,
                    border_radius=12,
                    padding=16,
                    content=ft.Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=12,
                        controls=[
                            ai_pitch_column,
                            ft.Divider(color=ft.Colors.WHITE_24),
                            player_pitch_column,
                        ],
                    ),
                ),
                play_area,
                result_text,
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[substitute_button, injury_button, referee_button],
                ),
                ft.Divider(),
                ft.Text("Round log", size=12, weight=ft.FontWeight.BOLD),
                log_view,
                ft.Row(controls=[back_button, rematch_button]),
            ],
        ),
    )

    page.run_task(start_match)

    return view
