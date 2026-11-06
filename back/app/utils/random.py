import secrets
import string
from collections.abc import Sequence
from typing import TypeVar

T = TypeVar("T")

ROOM_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def secure_choice(items: Sequence[T]) -> T:
    return secrets.choice(items)


def secure_unit_float() -> float:
    return secrets.randbelow(1_000_000) / 1_000_000


def generate_room_code(length: int = 6) -> str:
    return "".join(secrets.choice(ROOM_CODE_ALPHABET) for _ in range(length))


def generate_token(length: int = 32) -> str:
    return secrets.token_urlsafe(length)[:length]


def random_alphanumeric(length: int = 16) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))
