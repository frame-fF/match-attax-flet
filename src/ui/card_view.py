from __future__ import annotations

from typing import Callable, Optional

import flet as ft

from models import Card

STAR_COLOR = ft.Colors.AMBER_700
BASE_COLOR = ft.Colors.BLUE_GREY_700

CARD_WIDTH = 110
CARD_HEIGHT = 150


def card_control(
    card: Card,
    *,
    on_click: Optional[Callable[[ft.ControlEvent], None]] = None,
    selected: bool = False,
    dim: bool = False,
    key: Optional[str] = None,
) -> ft.Container:
    accent = STAR_COLOR if card.rarity == "star" else BASE_COLOR

    return ft.Container(
        key=key if key is not None else f"card-{card.id}",
        width=CARD_WIDTH,
        height=CARD_HEIGHT,
        padding=8,
        bgcolor=ft.Colors.SURFACE,
        border=ft.Border.all(3 if selected else 1, ft.Colors.YELLOW if selected else accent),
        border_radius=10,
        on_click=on_click if on_click is not None else None,
        opacity=0.5 if dim else 1,
        content=ft.Column(
            spacing=3,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Text(card.position, size=10, color=accent, weight=ft.FontWeight.BOLD),
                ft.Text(card.name, size=13, weight=ft.FontWeight.BOLD, max_lines=2),
                ft.Text(card.team, size=10, color=ft.Colors.ON_SURFACE_VARIANT, max_lines=1),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(f"ATK {card.attack}", size=10, color=ft.Colors.RED_400),
                        ft.Text(f"DEF {card.defense}", size=10, color=ft.Colors.GREEN_400),
                    ],
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(f"SPD {card.speed}", size=10, color=ft.Colors.BLUE_400),
                        ft.Text(f"€{card.price}m", size=10, color=ft.Colors.AMBER_300),
                    ],
                ),
            ],
        ),
    )


def empty_slot_control(
    position: str,
    *,
    on_click: Optional[Callable[[ft.ControlEvent], None]] = None,
    key: Optional[str] = None,
) -> ft.Container:
    return ft.Container(
        key=key,
        width=CARD_WIDTH,
        height=CARD_HEIGHT,
        padding=8,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        border=ft.Border.all(2, ft.Colors.OUTLINE),
        border_radius=10,
        alignment=ft.Alignment.CENTER,
        on_click=on_click if on_click is not None else None,
        content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=6,
            controls=[
                ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE, size=26, color=ft.Colors.OUTLINE),
                ft.Text(position, size=11, color=ft.Colors.OUTLINE, weight=ft.FontWeight.BOLD),
            ],
        ),
    )
