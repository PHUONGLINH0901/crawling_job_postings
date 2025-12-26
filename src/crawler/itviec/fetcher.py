import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
}

class FetchError(RuntimeError):
    pass

@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type((requests.RequestException, FetchError)),
)
def fetch_html(url: str, session: requests.Session | None = None, timeout: int = 25) -> str:
    s = session or requests.Session()
    r = s.get(url, headers=HEADERS, timeout=timeout)
    if r.status_code >= 400:
        raise FetchError(f"HTTP {r.status_code} for {url}")
    return r.text
