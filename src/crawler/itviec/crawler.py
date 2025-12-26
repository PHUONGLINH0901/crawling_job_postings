from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from src.repositories.job_repo import save_job, job_exists
from src.config.configs import LIST_URL_ITVIEC, LIMIT
from src.driver.driver import build_driver
from src.utils.utils import sleep_human, normalize_url_no_query
from .parser import parse_job_detail


def main():
    driver = build_driver()
    success = fail = 0

    try:
        print("🔵 Open list page...")
        driver.get(LIST_URL_ITVIEC)

        # ✅ CHỜ LIST PAGE LOAD
        WebDriverWait(driver, 25).until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, "div.job-card")
            )
        )

        sleep_human(2.0, 3.0)

        soup = BeautifulSoup(driver.page_source, "lxml")
        job_cards = soup.select("div.job-card")[:LIMIT]

        print(f"✅ Found {len(job_cards)} jobs")

        for i, card in enumerate(job_cards, start=1):
            try:
                # ===== GET TITLE + URL =====
                h3 = card.select_one(
                    "h3[data-search--job-selection-target='jobTitle']"
                )
                if not h3:
                    continue

                title = h3.get_text(strip=True)
                job_url = normalize_url_no_query(h3.get("data-url"))
                if not job_url:
                    continue

                # ===== GET COMPANY NAME (LIST PAGE) =====
                company_el = card.select_one(
                    "a.text-rich-grey[href^='/companies']"
                )
                company_name = (
                    company_el.get_text(strip=True)
                    if company_el
                    else None
                )

                # ===== SKIP NẾU ĐÃ TỒN TẠI =====
                if title and company_name and job_exists(title, company_name):
                    print(f"⏭️ Skip (exists): {title} @ {company_name}")
                    continue

                print(f"[{i}/{LIMIT}] Open detail: {job_url}")

                # ===== OPEN DETAIL PAGE =====
                driver.get(job_url)

                WebDriverWait(driver, 20).until(
                    EC.presence_of_element_located((By.TAG_NAME, "h1"))
                )

                sleep_human(2.0, 3.0)

                html = driver.page_source
                if not html:
                    raise RuntimeError("Empty page_source")

                # ===== PARSE + SAVE =====
                job = parse_job_detail(html, job_url)
                save_job(job)

                success += 1
                print(f"✅ Saved: {job.title}")

            except Exception as e:
                fail += 1
                print("❌ Failed:", e)

                if not driver.window_handles:
                    print("⚠️ Chrome window closed, stop crawling")
                    break

                sleep_human(1.5, 2.5)

    finally:
        try:
            driver.quit()
        except Exception:
            pass

    print(f"\nDONE | Success: {success} | Fail: {fail}")


if __name__ == "__main__":
    main()
