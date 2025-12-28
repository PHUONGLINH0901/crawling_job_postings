import json
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup


def _clean_cookies(raw_cookies):
    cleaned = []
    for c in raw_cookies:
        same_site = c.get("sameSite")
        if same_site not in ("Strict", "Lax", "None"):
            same_site = "None" if c.get("secure", True) else "Lax"

        cleaned.append({
            "name": c["name"],
            "value": c["value"],
            "domain": c["domain"].lstrip("."),  # ⭐ RẤT QUAN TRỌNG
            "path": c.get("path", "/"),
            "secure": c.get("secure", True),
            "httpOnly": c.get("httpOnly", False),
            "sameSite": same_site,
        })
    return cleaned


def fetch_salary_with_cookie(job_url: str) -> str | None:
    try:
        with open(
            "src/crawler/itviec/cookies.json",  # 👉 path tuyệt đối
            "r",
            encoding="utf-8",
        ) as f:
            cookies = _clean_cookies(json.load(f))
    except Exception as e:
        print("❌ Cannot read cookies:", e)
        return None

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            )
        )

        # ✅ PHẢI MỞ DOMAIN TRƯỚC
        page = context.new_page()
        page.goto("https://itviec.com", wait_until="domcontentloaded")
        page.wait_for_timeout(1500)

        # ✅ SAU ĐÓ MỚI ADD COOKIE
        context.add_cookies(cookies)

        # 👉 Reload để cookie có hiệu lực
        page.goto(job_url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(3000)

        soup = BeautifulSoup(page.content(), "html.parser")
        browser.close()

    salary_el = soup.select_one("span.ips-2.fw-500")
    return salary_el.get_text(strip=True) if salary_el else None
