import time
import uuid
import random
import re
from datetime import datetime, timedelta
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

from src.schemas.job import (
    JobPosting,
    JobRequirements,
    JobType,
    JobLevel,
)
from src.repositories.job_repo import save_job


# ================= CONFIG =================
LIST_URL = "https://itviec.com/it-jobs/python"
LIMIT = 5


# ================= UTIL =================
def sleep_human(a=1.5, b=3.0):
    time.sleep(random.uniform(a, b))


def normalize_url_no_query(url: str):
    if not url:
        return None
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}{p.path}"


def parse_posted_date(text: str):
    if not text:
        return None
    m = re.search(r"(\d+)\s+day", text)
    if m:
        return datetime.now() - timedelta(days=int(m.group(1)))
    return None


def detect_level(title: str):
    t = title.lower()
    if "intern" in t:
        return JobLevel.INTERN
    if "fresher" in t:
        return JobLevel.FRESHER
    if "junior" in t or "jr" in t:
        return JobLevel.JUNIOR
    if "senior" in t or "sr" in t:
        return JobLevel.SENIOR
    if "lead" in t:
        return JobLevel.LEAD
    if "manager" in t:
        return JobLevel.MANAGER
    if "mid" in t:
        return JobLevel.MIDDLE
    return None


def detect_job_type(work_mode: str):
    if not work_mode:
        return JobType.FULL_TIME
    w = work_mode.lower()
    if "remote" in w:
        return JobType.REMOTE
    if "hybrid" in w:
        return JobType.HYBRID
    return JobType.FULL_TIME


# ================= SELENIUM =================
def build_driver():
    options = Options()
    options.add_argument("--window-size=1366,768")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options,
    )
    driver.set_page_load_timeout(60)
    return driver


# ================= MAIN =================
def main():
    driver = build_driver()
    success = fail = 0

    try:
        print("🔵 Mở trang list job...")
        driver.get(LIST_URL)

        WebDriverWait(driver, 25).until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, "div.job-card")
            )
        )

        sleep_human()
        soup = BeautifulSoup(driver.page_source, "lxml")
        job_cards = soup.select("div.job-card")[:LIMIT]

        print(f"✅ Tìm thấy {len(job_cards)} job, bắt đầu cào...")

        for i, card in enumerate(job_cards, start=1):
            try:
                # ===== LIST PAGE =====
                h3 = card.select_one(
                    "h3[data-search--job-selection-target='jobTitle']"
                )
                if not h3:
                    continue

                job_url = normalize_url_no_query(h3.get("data-url"))

                print(f"[{i}/{LIMIT}] Mở detail: {job_url}")
                driver.get(job_url)
                sleep_human(2.0, 3.0)

                detail = BeautifulSoup(driver.page_source, "lxml")

                # ===== BASIC INFO =====
                title = detail.select_one("h1").get_text(strip=True)
                company_name = detail.select_one(
                    "div.employer-name"
                ).get_text(strip=True)

                # ===== SALARY =====
                salary_el = detail.select_one("div.salary span")
                salary_text = (
                    salary_el.get_text(strip=True) if salary_el else None
                )

                # ===== LOCATIONS =====
                locations = [
                    s.get_text(strip=True)
                    for s in detail.select("span.normal-text.text-rich-grey")
                ]
                location = " | ".join(locations) if locations else None

                # ===== WORK MODE =====
                work_mode_el = detail.find(
                    "span", string=re.compile("Hybrid|Remote|Onsite")
                )
                work_mode = (
                    work_mode_el.get_text(strip=True)
                    if work_mode_el
                    else None
                )

                # ===== POSTED DATE =====
                posted_el = detail.find(
                    string=re.compile(r"Posted\s+\d+\s+days")
                )
                posted_date = parse_posted_date(posted_el)

                # ===== SKILLS =====
                skills = [
                    a.get_text(strip=True).lower()
                    for a in detail.select("a.itag")
                ]

                # ===== DESCRIPTION =====
                desc_block = detail.find(
                    "h2", string=re.compile("Job description")
                )
                description = (
                    desc_block.find_parent("div")
                    .get_text("\n", strip=True)
                    if desc_block
                    else ""
                )

                # ===== REQUIREMENTS =====
                req_block = detail.find(
                    "h2", string=re.compile("Your skills")
                )
                requirements_text = (
                    req_block.find_parent("div")
                    .get_text("\n", strip=True)
                    if req_block
                    else ""
                )

                # ===== BENEFITS =====
                benefit_block = detail.find(
                    "h2", string=re.compile("Why you'll love")
                )
                benefits = (
                    [
                        li.get_text(strip=True)
                        for li in benefit_block.find_parent("div").select(
                            "li"
                        )
                    ]
                    if benefit_block
                    else []
                )

                # ===== BUILD MODEL =====
                job = JobPosting(
                    job_id=str(uuid.uuid4()),
                    title=title,
                    company_name=company_name,
                    location=location,
                    is_remote=(
                        work_mode is not None
                        and "remote" in work_mode.lower()
                    ),
                    job_type=detect_job_type(work_mode),
                    level=detect_level(title),
                    description=description,
                    requirements_text=requirements_text,
                    requirements=JobRequirements(
                        required_skills=skills
                    ),
                    salary_min=None,
                    salary_max=None,
                    salary_currency="USD"
                    if salary_text and "usd" in salary_text.lower()
                    else "VND",
                    salary_text=salary_text,
                    benefits=benefits,
                    source="itviec",
                    source_url=job_url,
                    posted_date=posted_date,
                    crawled_at=datetime.now(),
                    text_vector=None,
                )

                save_job(job)
                success += 1
                print(f"✅ Saved: {title}")
                sleep_human()

            except Exception as e:
                fail += 1
                print("❌ Failed:", e)
                sleep_human(1.0, 2.0)

    finally:
        driver.quit()

    print(f"\nDONE | Success: {success} | FAIL: {fail}")


if __name__ == "__main__":
    main()
