from fastapi import APIRouter

from app.api.v1 import health
from app.modules.achievements.router import (
    achievements_router,
    user_achievements_router,
)
from app.modules.admin.router import router as admin_router
from app.modules.auth.router import router as auth_router
from app.modules.cards.collection_router import router as collection_router
from app.modules.cards.router import router as cards_router
from app.modules.economy.router import router as economy_router
from app.modules.games.router import router as games_router
from app.modules.packs.router import history_router as pack_history_router
from app.modules.packs.router import router as packs_router
from app.modules.players.router import router as players_router
from app.modules.pvp.router import router as pvp_router
from app.modules.quests.router import router as quests_router
from app.modules.ratings.router import router as leaderboard_router
from app.modules.squads.router import formations_router
from app.modules.squads.router import router as squads_router
from app.modules.users.router import router as users_router
from app.websocket.pvp_ws import router as pvp_ws_router

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth_router)
api_router.include_router(user_achievements_router)
api_router.include_router(users_router)
api_router.include_router(collection_router)
api_router.include_router(players_router)
api_router.include_router(cards_router)
api_router.include_router(economy_router)
api_router.include_router(packs_router)
api_router.include_router(pack_history_router)
api_router.include_router(games_router)
api_router.include_router(leaderboard_router)
api_router.include_router(pvp_router)
api_router.include_router(quests_router)
api_router.include_router(squads_router)
api_router.include_router(formations_router)
api_router.include_router(achievements_router)
api_router.include_router(admin_router)
api_router.include_router(pvp_ws_router)

# Feature module routers are registered here as blocks are implemented:
# quests, achievements, admin, pvp quiz content, ...

