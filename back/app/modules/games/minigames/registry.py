from app.modules.games.minigames.base import BaseMiniGame
from app.modules.games.minigames.draft import DraftGame
from app.modules.games.minigames.higher_lower import HigherLowerGame
from app.modules.games.minigames.hints import (
    GuessThePlayerGame,
    MysteryPlayerGame,
)
from app.modules.games.minigames.penalty import PenaltyGame
from app.modules.games.minigames.tiki_taka_toe import TikiTakaToeGame

HANDLERS: dict[str, BaseMiniGame] = {
    game.code: game
    for game in (
        DraftGame(),
        GuessThePlayerGame(),
        MysteryPlayerGame(),
        PenaltyGame(),
        TikiTakaToeGame(),
        HigherLowerGame(),
    )
}


def get_handler(code: str) -> BaseMiniGame | None:
    return HANDLERS.get(code)
