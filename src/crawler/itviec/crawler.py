# src/crawler/itviec/crawler.py

from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
import time

from src.repositories.job_repo import save_job, job_exists
from src.config.configs import LIST_URL_ITVIEC, LIMIT
from src.driver.driver import build_driver
from src.utils.utils import sleep_human, normalize_url_no_query
from src.utils.salary_fetcher import fetch_salary_with_cookie
from .parser import parse_job_detail


# =====================================================
# PAGINATION (MATCH HTML ITVIEC)
# =====================================================
def has_pagination(soup: BeautifulSoup) -> bool:
    return bool(soup.select_one("nav.ipagination"))


def get_max_page(soup: BeautifulSoup) -> int:
    pages = []
    for a in soup.select("nav.ipagination a"):
        t = a.get_text(strip=True)
        if t.isdigit():
            pages.append(int(t))
    return max(pages) if pages else 1


def build_page_url(base_url: str, page: int) -> str:
    parsed = urlparse(base_url)
    qs = parse_qs(parsed.query)
    qs["page"] = [str(page)]
    return urlunparse(parsed._replace(query=urlencode(qs, doseq=True)))


# =====================================================
# SCROLL (ITVIEC LOAD BẰNG JS)
# =====================================================
def force_scroll(driver, times=3):
    for _ in range(times):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2.5)
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(1.0)


# =====================================================
# MAIN
# =====================================================
def main():
    driver = build_driver()
    success = fail = crawled = 0

    try:
        print("🔵 Open list page...")
        driver.get(LIST_URL_ITVIEC)

        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )

        force_scroll(driver, times=3)
        soup = BeautifulSoup(driver.page_source, "lxml")

        # ===== DETECT PAGINATION =====
        if has_pagination(soup):
            max_page = get_max_page(soup)
            print(f"🔁 Pagination detected: {max_page} pages")
            page_urls = [
                build_page_url(LIST_URL_ITVIEC, p)
                for p in range(1, max_page + 1)
            ]
        else:
            print("🔁 No pagination")
            page_urls = [LIST_URL_ITVIEC]

        # ===== LOOP PAGE =====
        for page_idx, page_url in enumerate(page_urls, start=1):
            if crawled >= LIMIT:
                break

            print(f"\n➡️ Page {page_idx}: {page_url}")
            driver.get(page_url)

            WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )

            force_scroll(driver, times=2)
            soup = BeautifulSoup(driver.page_source, "lxml")
            job_cards = soup.select("div.job-card")

            print(f"✅ Found {len(job_cards)} jobs")

            for card in job_cards:
                if crawled >= LIMIT:
                    break

                try:
                    h3 = card.select_one(
                        "h3[data-search--job-selection-target='jobTitle']"
                    )
                    if not h3:
                        continue

                    title = h3.get_text(strip=True)
                    job_url = normalize_url_no_query(h3.get("data-url"))

                    company_el = card.select_one(
                        "a.text-rich-grey[href^='/companies']"
                    )
                    company_name = (
                        company_el.get_text(strip=True)
                        if company_el else None
                    )

                    if title and company_name and job_exists(title, company_name):
                        print(f"⏭️ Skip (exists): {title} @ {company_name}")
                        continue

                    print(f"🔍 Open detail: {job_url}")
                    driver.get(job_url)

                    WebDriverWait(driver, 20).until(
                        EC.presence_of_element_located((By.TAG_NAME, "h1"))
                    )

                    sleep_human(2.0, 3.0)
                    html = driver.page_source

                    # 1️⃣ PARSE HTML (KHÔNG LIÊN QUAN LOGIN)
                    job = parse_job_detail(html, job_url)

                    # 2️⃣ NẾU CHƯA CÓ LƯƠNG → FETCH BẰNG COOKIE
                    if not job.salary_text:
                        salary_text = fetch_salary_with_cookie(job_url)
                        if salary_text:
                            job.salary_text = salary_text

                    save_job(job)

                    crawled += 1
                    success += 1
                    print(f"✅ Saved ({crawled}): {job.title}")

                except Exception as e:
                    fail += 1
                    print("❌ Failed:", e)
                    sleep_human(1.5, 2.5)

    finally:
        driver.quit()

    print(f"\nDONE | Success: {success} | Fail: {fail}")


if __name__ == "__main__":
    main()
