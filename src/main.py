from pathlib import Path

import flet as ft

from ai import ai_choose_tactics
from ai_squad import build_ai_bench, build_ai_squad
from models import load_cards
from squad import Squad
from ui.match_view import build_match_view
from ui.squad_builder_view import build_squad_builder_view

CARDS_PATH = Path(__file__).parent / "data" / "cards.json"
BUDGET = 55.0


def main(page: ft.Page):
    page.title = "Match Attax"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    pool = load_cards(CARDS_PATH)

    def show_squad_builder() -> None:
        page.controls = [build_squad_builder_view(page, pool, BUDGET, on_play=on_play)]
        page.update()

    def on_play(squad: Squad, selected_tactics: set[str]) -> None:
        player_xi = squad.starting_xi()
        player_bench = squad.bench_cards()
        ai_xi = build_ai_squad(pool, squad.formation, BUDGET)
        ai_bench = build_ai_bench(pool, ai_xi)
        ai_tactics = ai_choose_tactics()
        page.controls = [
            build_match_view(
                page,
                player_xi,
                player_bench,
                selected_tactics,
                squad.formation,
                ai_xi,
                ai_bench,
                ai_tactics,
                squad.formation,
                on_back=show_squad_builder,
            )
        ]
        page.update()

    show_squad_builder()


if __name__ == "__main__":
    ft.run(main)
