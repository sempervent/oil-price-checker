import httpx
from tenacity import retry, stop_after_attempt, wait_exponential_jitter


def build_client(timeout: float = 60.0) -> httpx.AsyncClient:
    headers: dict[str, str] = {"Accept": "application/json"}
    return httpx.AsyncClient(timeout=timeout, headers=headers, follow_redirects=True)


@retry(
    stop=stop_after_attempt(4),
    wait=wait_exponential_jitter(initial=1, max=60),
    reraise=True,
)
async def get_json(url: str, params: dict[str, str] | None = None) -> dict:
    async with build_client() as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        return r.json()


@retry(
    stop=stop_after_attempt(4),
    wait=wait_exponential_jitter(initial=1, max=60),
    reraise=True,
)
async def get_text(url: str, headers: dict[str, str] | None = None) -> tuple[str, str | None]:
    async with build_client() as client:
        r = await client.get(url, headers=headers or {})
        r.raise_for_status()
        return r.text, r.headers.get("content-type")
