from enum import StrEnum


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"


class TokenType(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"


class UserRole(StrEnum):
    USER = "user"
    ADMIN = "admin"
    SUPERADMIN = "superadmin"


class AccountStatus(StrEnum):
    ACTIVE = "active"
    BLOCKED = "blocked"
    DELETED = "deleted"


class WalletTransactionType(StrEnum):
    GAME_REWARD = "GAME_REWARD"
    PACK_PURCHASE = "PACK_PURCHASE"
    DAILY_QUEST_REWARD = "DAILY_QUEST_REWARD"
    TOURNAMENT_REWARD = "TOURNAMENT_REWARD"
    ACHIEVEMENT_REWARD = "ACHIEVEMENT_REWARD"
    ADMIN_ADJUSTMENT = "ADMIN_ADJUSTMENT"
    REFUND = "REFUND"


class GameSessionStatus(StrEnum):
    STARTED = "STARTED"
    COMPLETED = "COMPLETED"
    EXPIRED = "EXPIRED"


class RatingReason(StrEnum):
    MATCH = "MATCH"
    SEASON_RESET = "SEASON_RESET"
    ADMIN_ADJUSTMENT = "ADMIN_ADJUSTMENT"


class QuestPeriod(StrEnum):
    DAILY = "daily"
    WEEKLY = "weekly"


class QuestStatus(StrEnum):
    AVAILABLE = "AVAILABLE"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CLAIMED = "CLAIMED"
    EXPIRED = "EXPIRED"


class QuestEventType(StrEnum):
    PLAY_GAME = "PLAY_GAME"
    WIN_GAME = "WIN_GAME"
    SCORE_POINTS = "SCORE_POINTS"
    OPEN_PACK = "OPEN_PACK"


class AchievementConditionType(StrEnum):
    GAMES_PLAYED = "GAMES_PLAYED"
    PVP_WINS = "PVP_WINS"
    SCORE_POINTS = "SCORE_POINTS"
    PACKS_OPENED = "PACKS_OPENED"


class CardRarity(StrEnum):
    COMMON = "common"
    RARE = "rare"
    SPECIAL = "special"
    WORLD_CLASS = "world_class"
    ICON = "icon"
    LEGEND = "legend"


FOOTBALL_POSITIONS: list[str] = [
    "GK",
    "CB",
    "LB",
    "RB",
    "LWB",
    "RWB",
    "CDM",
    "CM",
    "CAM",
    "LM",
    "RM",
    "LW",
    "RW",
    "CF",
    "ST",
]


