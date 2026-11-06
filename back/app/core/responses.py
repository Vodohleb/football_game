from typing import Any


def success(
    data: Any = None,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {"success": True, "data": data, "meta": meta}


def error(
    code: str,
    message: str,
    details: Any = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"code": code, "message": message}
    if details is not None:
        payload["details"] = details
    return {"success": False, "error": payload}
