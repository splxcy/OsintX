import asyncio
from typing import Any
import httpx

DEFAULT_HEADERS = {
    "User-Agent": "OsintX/1.0 (+https://github.com/splxcy/OsintX)",
    "Accept": "application/json, text/plain, */*",
}

_semaphore = asyncio.Semaphore(12)


def get_async_client(timeout: float = 7.0, headers: dict[str, str] | None = None) -> httpx.AsyncClient:
    merged_headers = {**DEFAULT_HEADERS, **(headers or {})}
    return httpx.AsyncClient(
        timeout=httpx.Timeout(timeout, connect=4.0),
        headers=merged_headers,
        follow_redirects=True,
    )


async def fetch_json(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 7.0,
) -> tuple[int | None, dict[str, Any] | list[Any] | None, str | None]:
    async with _semaphore:
        try:
            async with get_async_client(timeout=timeout, headers=headers) as client:
                resp = await client.get(url, params=params)
                if resp.status_code >= 400:
                    return resp.status_code, None, f"HTTP {resp.status_code}"
                return resp.status_code, resp.json(), None
        except httpx.TimeoutException:
            return None, None, "Timeout"
        except httpx.HTTPError as exc:
            return None, None, str(exc)
        except ValueError:
            return None, None, "Invalid JSON response"


async def fetch_text(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 7.0,
) -> tuple[int | None, str | None, str | None]:
    async with _semaphore:
        try:
            async with get_async_client(timeout=timeout, headers=headers) as client:
                resp = await client.get(url, params=params)
                return resp.status_code, resp.text, None
        except httpx.TimeoutException:
            return None, None, "Timeout"
        except httpx.HTTPError as exc:
            return None, None, str(exc)
