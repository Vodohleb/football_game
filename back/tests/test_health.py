from httpx import AsyncClient

from app.core.config import settings


async def test_liveness_envelope(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["status"] == "ok"
    assert body["data"]["environment"] == settings.environment
    assert body["meta"] is None


async def test_v1_liveness(client: AsyncClient) -> None:
    response = await client.get(f"{settings.api_v1_prefix}/health/live")

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "ok"


async def test_request_id_header_is_generated(client: AsyncClient) -> None:
    response = await client.get("/health")

    request_id = response.headers.get(settings.request_id_header)
    assert request_id
    assert len(request_id) == 32


async def test_request_id_header_is_propagated(client: AsyncClient) -> None:
    response = await client.get("/health", headers={settings.request_id_header: "abc123"})

    assert response.headers[settings.request_id_header] == "abc123"


async def test_not_found_uses_error_envelope(client: AsyncClient) -> None:
    response = await client.get(f"{settings.api_v1_prefix}/unknown-endpoint")

    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "NOT_FOUND"


async def test_openapi_available(client: AsyncClient) -> None:
    response = await client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/health" in paths
    assert f"{settings.api_v1_prefix}/health/live" in paths
