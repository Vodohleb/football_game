from app.modules.achievements.models import Achievement, UserAchievement
from app.modules.admin.models import (
    AntiCheatEvent,
    AppSetting,
    AuditLog,
    ContentVersion,
    DailyLoginReward,
)
from app.modules.auth.models import (
    EmailVerificationToken,
    PasswordResetToken,
    RefreshToken,
)
from app.modules.cards.models import PlayerCard, UserCard
from app.modules.catalog.models import Club, Country, League
from app.modules.economy.models import Wallet, WalletTransaction, XpAward
from app.modules.games.models import (
    GameQuestion,
    GameResult,
    GameSession,
    GameType,
)
from app.modules.packs.models import Pack, PackOpening, PackRarityProbability
from app.modules.players.models import (
    DataImportJob,
    PlayerAttribute,
    PlayerCareerEntry,
    PlayerCatalog,
    PlayerFact,
)
from app.modules.profiles.models import Profile
from app.modules.pvp.models import (
    PvpMatch,
    PvpMatchPlayer,
    PvpRoom,
    PvpRoomMember,
)
from app.modules.quests.models import Quest, UserQuest
from app.modules.ratings.models import RatingHistory, Season, UserRating
from app.modules.squads.models import Squad, SquadPlayer
from app.modules.users.models import User, UserSettings

__all__ = [
    "Achievement",
    "AntiCheatEvent",
    "AppSetting",
    "AuditLog",
    "Club",
    "ContentVersion",
    "Country",
    "DailyLoginReward",
    "DataImportJob",
    "EmailVerificationToken",
    "GameQuestion",
    "GameResult",
    "GameSession",
    "GameType",
    "League",
    "PasswordResetToken",
    "Pack",
    "PackOpening",
    "PackRarityProbability",
    "PlayerAttribute",
    "PlayerCard",
    "PlayerCareerEntry",
    "PlayerCatalog",
    "PlayerFact",
    "Profile",
    "PvpMatch",
    "PvpMatchPlayer",
    "PvpRoom",
    "PvpRoomMember",
    "Quest",
    "RatingHistory",
    "RefreshToken",
    "Season",
    "Squad",
    "SquadPlayer",
    "User",
    "UserAchievement",
    "UserCard",
    "UserQuest",
    "UserRating",
    "UserSettings",
    "Wallet",
    "WalletTransaction",
    "XpAward",
]
