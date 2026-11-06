import asyncio
import os
import time

import httpx


def percentile(values: list[float], ratio: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(int(ratio * (len(ordered) - 1)), len(ordered) - 1)
    return ordered[index]


async def run_endpoint(
    client: httpx.AsyncClient,
    endpoint: str,
    total: int,
    concurrency: int,
) -> None:
    semaphore = asyncio.Semaphore(concurrency)
    latencies: list[float] = []
    statuses: dict[int, int] = {}

    async def hit() -> None:
        async with semaphore:
            started = time.perf_counter()
            try:
                response = await client.get(endpoint)
                status = response.status_code
            except Exception:
                status = 0
            latencies.append(time.perf_counter() - started)
            statuses[status] = statuses.get(status, 0) + 1

    started = time.perf_counter()
    await asyncio.gather(*(hit() for _ in range(total)))
    elapsed = time.perf_counter() - started
    rps = total / elapsed if elapsed > 0 else 0.0
    errors = sum(count for status, count in statuses.items() if status == 0 or status >= 500)
    print(
        f"{endpoint}: n={total} rps={rps:.1f} "
        f"p50={percentile(latencies, 0.50) * 1000:.1f}ms "
        f"p95={percentile(latencies, 0.95) * 1000:.1f}ms "
        f"max={max(latencies) * 1000:.1f}ms "
        f"errors={errors} statuses={statuses}"
    )


async def main() -> None:
    base_url = os.environ.get("BASE_URL", "http://localhost:8000")
    total = int(os.environ.get("REQUESTS_PER_ENDPOINT", "100"))
    concurrency = int(os.environ.get("CONCURRENCY", "20"))
    token = os.environ.get("TOKEN")

    endpoints = [
        "/health",
        "/api/v1/players?limit=20",
        "/api/v1/cards?limit=20",
        "/api/v1/leaderboard/global",
    ]
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
        endpoints.extend(
            [
                "/api/v1/users/me",
                "/api/v1/quests/daily",
                "/api/v1/economy/wallet",
            ]
        )

    async with httpx.AsyncClient(
        base_url=base_url, headers=headers, timeout=15.0
    ) as client:
        for endpoint in endpoints:
            await run_endpoint(client, endpoint, total, concurrency)


if __name__ == "__main__":
    asyncio.run(main())
