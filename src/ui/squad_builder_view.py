from __future__ import annotations

from typing import Callable

import flet as ft

from models import DEFAULT_FORMATION, OUTFIELD_SLOTS, POSITION_MIN, Card, Formation
from squad import Squad, SquadSlot
from tactics import MAX_SELECTED, TACTIC_OPTIONS
from ui.card_view import CARD_HEIGHT, CARD_WIDTH, card_control, empty_slot_control

PITCH_ROW_ORDER = ["FWD", "MID", "DEF", "GK"]
STEPPER_POSITIONS = ["DEF", "MID", "FWD"]

TACTIC_INFO = {
    "AGENT": ("+€5m budget", ft.Colors.BLUE_400),
    "INJURY": ("Force opponent sub", ft.Colors.PINK_400),
    "REFEREE": ("-5 opponent rating", ft.Colors.ORANGE_400),
    "VAR": ("Challenge a goal", ft.Colors.CYAN_400),
}


def build_squad_builder_view(
    page: ft.Page,
    pool: list[Card],
    budget: float,
    on_play: Callable[[Squad, set[str]], None],
) -> ft.Control:
    squad = Squad(budget=budget, formation=DEFAULT_FORMATION)
    selected_tactics: set[str] = set()

    budget_text = ft.Text(size=14, weight=ft.FontWeight.BOLD)
    remaining_text = ft.Text(size=13, weight=ft.FontWeight.BOLD)
    count_texts = {p: ft.Text(size=14, weight=ft.FontWeight.BOLD) for p in STEPPER_POSITIONS}

    pitch_column = ft.Column(spacing=16, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
    bench_column = ft.Column(spacing=10)

    def _formation_counts() -> dict[str, int]:
        return {"DEF": squad.formation.df, "MID": squad.formation.mid, "FWD": squad.formation.fwd}

    def _remaining_outfield() -> int:
        return OUTFIELD_SLOTS - sum(_formation_counts().values())

    def _adjust_formation(position: str, delta: int) -> Callable[[ft.ControlEvent], None]:
        def handler(e: ft.ControlEvent) -> None:
            counts = _formation_counts()
            counts[position] += delta
            new_formation = Formation(
                name=f"{counts['DEF']}-{counts['MID']}-{counts['FWD']}",
                gk=1,
                df=counts["DEF"],
                mid=counts["MID"],
                fwd=counts["FWD"],
            )
            squad.set_formation(new_formation)
            refresh()

        return handler

    minus_buttons = {
        p: ft.IconButton(
            key=f"{p.lower()}_minus", icon=ft.Icons.REMOVE_CIRCLE_OUTLINE, on_click=_adjust_formation(p, -1)
        )
        for p in STEPPER_POSITIONS
    }
    plus_buttons = {
        p: ft.IconButton(
            key=f"{p.lower()}_plus", icon=ft.Icons.ADD_CIRCLE_OUTLINE, on_click=_adjust_formation(p, 1)
        )
        for p in STEPPER_POSITIONS
    }

    def _toggle_tactic(option: str) -> Callable[[ft.ControlEvent], None]:
        def handler(e: ft.ControlEvent) -> None:
            if option in selected_tactics:
                selected_tactics.remove(option)
                if option == "AGENT":
                    squad.budget -= 5
            elif len(selected_tactics) < MAX_SELECTED:
                selected_tactics.add(option)
                if option == "AGENT":
                    squad.budget += 5
            refresh()

        return handler

    tactic_tiles = {
        option: ft.Container(
            key=f"tactic_{option.lower()}",
            width=CARD_WIDTH,
            height=CARD_HEIGHT,
            padding=8,
            bgcolor=ft.Colors.SURFACE,
            border_radius=10,
            on_click=_toggle_tactic(option),
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
                controls=[
                    ft.Text(option, size=15, weight=ft.FontWeight.BOLD, color=TACTIC_INFO[option][1]),
                    ft.Text(TACTIC_INFO[option][0], size=10, text_align=ft.TextAlign.CENTER),
                ],
            ),
        )
        for option in TACTIC_OPTIONS
    }

    play_button = ft.Button(
        key="play_btn",
        content="Play",
        bgcolor=ft.Colors.BLUE_600,
        color=ft.Colors.WHITE,
        on_click=lambda e: on_play(squad, selected_tactics),
    )

    def refresh() -> None:
        pitch_column.controls = _build_pitch_rows()
        bench_column.controls = [
            _slot_control(slot, f"bench-{i}") for i, slot in enumerate(squad.bench_slots)
        ]
        budget_text.value = f"€{squad.remaining_budget:.1f}m Budget"

        counts = _formation_counts()
        left = _remaining_outfield()
        for position in STEPPER_POSITIONS:
            count_texts[position].value = str(counts[position])
            minus_buttons[position].disabled = counts[position] <= POSITION_MIN
            plus_buttons[position].disabled = left <= 0

        for option, tile in tactic_tiles.items():
            selected = option in selected_tactics
            tile.border = ft.Border.all(3 if selected else 1, ft.Colors.YELLOW if selected else TACTIC_INFO[option][1])
            tile.opacity = 1 if selected or len(selected_tactics) < MAX_SELECTED else 0.4

        remaining_text.value = f"Remaining: {left}"
        remaining_text.color = ft.Colors.RED_400 if left > 0 else ft.Colors.GREEN_400
        play_button.disabled = not (
            left == 0 and squad.is_ready_to_play() and len(selected_tactics) == MAX_SELECTED
        )
        page.update()

    def _slot_control(slot: SquadSlot, key: str) -> ft.Container:
        if slot.card is None:
            return empty_slot_control(slot.position, on_click=_on_slot_click(slot), key=key)
        return card_control(slot.card, on_click=_on_slot_click(slot), key=key)

    def _build_pitch_rows() -> list[ft.Row]:
        rows = []
        for position in PITCH_ROW_ORDER:
            slots = [
                (i, slot) for i, slot in enumerate(squad.starting_slots) if slot.position == position
            ]
            if not slots:
                continue
            rows.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=10,
                    controls=[_slot_control(slot, f"start-{i}") for i, slot in slots],
                )
            )
        return rows

    def _on_slot_click(slot: SquadSlot) -> Callable[[ft.ControlEvent], None]:
        def handler(e: ft.ControlEvent) -> None:
            if slot.card is None:
                _open_assign_dialog(slot)
            else:
                _open_remove_dialog(slot)

        return handler

    def _open_assign_dialog(slot: SquadSlot) -> None:
        candidates = [c for c in pool if squad.can_assign(slot, c)]

        def pick(card: Card) -> Callable[[ft.ControlEvent], None]:
            def handler(e: ft.ControlEvent) -> None:
                squad.assign(slot, card)
                page.pop_dialog()
                refresh()

            return handler

        options: list[ft.Control] = [
            card_control(c, on_click=pick(c), key=f"pick-{c.id}") for c in candidates
        ]
        if not options:
            options = [ft.Text("No affordable players for this position.")]

        dialog = ft.AlertDialog(
            key="assign_dialog",
            title=ft.Text(f"Choose {slot.position}"),
            content=ft.Container(
                width=380,
                height=420,
                content=ft.Row(wrap=True, spacing=8, run_spacing=8, controls=options),
            ),
            actions=[ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog())],
            scrollable=True,
        )
        page.show_dialog(dialog)

    def _open_remove_dialog(slot: SquadSlot) -> None:
        card = slot.card
        assert card is not None

        def do_remove(e: ft.ControlEvent) -> None:
            squad.remove(slot)
            page.pop_dialog()
            refresh()

        dialog = ft.AlertDialog(
            key="remove_dialog",
            title=ft.Text(card.name),
            content=ft.Text(f"Remove {card.name} ({card.team}) from your squad?"),
            actions=[
                ft.TextButton("Remove", key="remove_confirm", on_click=do_remove),
                ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
            ],
        )
        page.show_dialog(dialog)

    def _formation_stepper(position: str) -> ft.Column:
        return ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=2,
            controls=[
                ft.Text(position, size=11, weight=ft.FontWeight.BOLD),
                ft.Row(
                    spacing=0,
                    controls=[minus_buttons[position], count_texts[position], plus_buttons[position]],
                ),
            ],
        )

    refresh()

    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Icon(ft.Icons.ARROW_BACK),
                        ft.Text("Build your squad", size=18, weight=ft.FontWeight.BOLD),
                        ft.Icon(ft.Icons.HELP_OUTLINE),
                    ],
                ),
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Text("Substitutes", size=13, weight=ft.FontWeight.BOLD),
                                bench_column,
                            ]
                        ),
                        ft.Container(
                            expand=True,
                            bgcolor=ft.Colors.GREEN_900,
                            border_radius=12,
                            padding=16,
                            content=pitch_column,
                        ),
                        ft.Column(
                            controls=[
                                ft.Text(f"Tactics (pick {MAX_SELECTED})", size=13, weight=ft.FontWeight.BOLD),
                                *[tactic_tiles[option] for option in TACTIC_OPTIONS],
                            ]
                        ),
                    ],
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=16,
                    controls=[_formation_stepper(p) for p in STEPPER_POSITIONS] + [remaining_text],
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[budget_text, play_button],
                ),
            ],
        ),
    )
