# src/crawler/itviec/parser.py

import re
import uuid
from datetime import datetime
from bs4 import BeautifulSoup

from src.schemas.job import JobPosting, JobRequirements
from src.utils.utils import (
    detect_job_type,
    detect_level,
    parse_posted_date,
)


# =====================================================
# HELPERS
# =====================================================
def safe_text(el, default=None):
    return el.get_text(strip=True) if el else default


def extract_location(detail: BeautifulSoup):
    locations = []
    for s in detail.select("span.normal-text.text-rich-grey"):
        t = s.get_text(strip=True)

        # loại bỏ text không phải location
        if re.search(r"posted", t, re.I):
            continue
        if t.lower() in ("hybrid", "remote", "onsite"):
            continue

        locations.append(t)

    return " | ".join(locations) if locations else None


# =====================================================
# MAIN PARSER
# =====================================================
def parse_job_detail(html: str, job_url: str) -> JobPosting:
    soup = BeautifulSoup(html, "lxml")

    # ================= BASIC =================
    title = safe_text(soup.select_one("h1"), "UNKNOWN_TITLE")

    company_el = soup.select_one("div.employer-name") or soup.select_one(
        "a[href^='/companies']"
    )
    company_name = safe_text(company_el, "UNKNOWN_COMPANY")

    # ================= SALARY (TEXT ONLY) =================
    salary_el = soup.select_one("div.salary span")
    salary_text = safe_text(salary_el)

    # ================= LOCATION =================
    location = extract_location(soup)

    # ================= WORK MODE =================
    work_mode_el = soup.find(
        "span", string=re.compile("Hybrid|Remote|Onsite", re.I)
    )
    work_mode = safe_text(work_mode_el)

    is_remote = bool(work_mode and "remote" in work_mode.lower())

    # ================= POSTED DATE =================
    posted_text = soup.find(string=re.compile(r"Posted", re.I))
    posted_date = parse_posted_date(posted_text)

    # ================= SKILLS =================
    skills = [
        safe_text(a).lower()
        for a in soup.select("a.itag")
        if safe_text(a)
    ]

    # ================= POSITION (Job Expertise) =================
    position = None
    pos_label = soup.find(string=re.compile("Job Expertise", re.I))
    if pos_label:
        tag = pos_label.find_parent("div").select_one("a.itag")
        position = safe_text(tag)

    # ================= JOB DOMAIN =================
    job_domain = []
    domain_label = soup.find(string=re.compile("Job Domain", re.I))
    if domain_label:
        job_domain = [
            d.get_text(strip=True)
            for d in domain_label.find_parent("div")
            .select("div.itag.bg-light-grey")
        ]

    # ================= DESCRIPTION =================
    desc_block = soup.find("h2", string=re.compile("Job description", re.I))
    description = (
        desc_block.find_parent("div").get_text("\n", strip=True)
        if desc_block else ""
    )

    # ================= REQUIREMENTS =================
    req_block = soup.find("h2", string=re.compile("Your skills", re.I))
    requirements_text = (
        req_block.find_parent("div").get_text("\n", strip=True)
        if req_block else ""
    )

    # ================= BENEFITS =================
    benefit_block = soup.find("h2", string=re.compile("Why you'll love", re.I))
    benefits = (
        [
            li.get_text(strip=True)
            for li in benefit_block.find_parent("div").select("li")
        ]
        if benefit_block else []
    )

    # ================= BUILD MODEL =================
    return JobPosting(
        job_id=str(uuid.uuid4()),
        title=title,
        company_name=company_name,
        location=location,
        is_remote=is_remote,
        job_type=detect_job_type(work_mode),
        position=position,
        job_domain=job_domain,
        level=detect_level(title),
        description=description,
        requirements_text=requirements_text,
        requirements=JobRequirements(
            required_skills=skills
        ),
        salary_min=None,      # xử lý ở salary_fetcher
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
