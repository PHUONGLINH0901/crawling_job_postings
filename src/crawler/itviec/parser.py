# src/crawler/itviec/parser.py

import re
import uuid
from datetime import datetime
from bs4 import BeautifulSoup

from src.schemas.job import JobPosting, JobRequirements
from src.utils.utils import detect_job_type, detect_level, parse_posted_date


def parse_job_detail(html: str, job_url: str) -> JobPosting:
    detail = BeautifulSoup(html, "lxml")

    title = detail.select_one("h1").get_text(strip=True)
    company_name = detail.select_one("div.employer-name").get_text(strip=True)

    salary_el = detail.select_one("div.salary span")
    salary_text = salary_el.get_text(strip=True) if salary_el else None

    locations = [
        s.get_text(strip=True)
        for s in detail.select("span.normal-text.text-rich-grey")
    ]
    location = " | ".join(locations) if locations else None

    work_mode_el = detail.find(
        "span", string=re.compile("Hybrid|Remote|Onsite")
    )
    work_mode = work_mode_el.get_text(strip=True) if work_mode_el else None

    posted_el = detail.find(
        string=re.compile(r"Posted\s+\d+\s+days")
    )
    posted_date = parse_posted_date(posted_el)

    skills = [
        a.get_text(strip=True).lower()
        for a in detail.select("a.itag")
    ]

    desc_block = detail.find("h2", string=re.compile("Job description"))
    description = (
        desc_block.find_parent("div").get_text("\n", strip=True)
        if desc_block else ""
    )

    req_block = detail.find("h2", string=re.compile("Your skills"))
    requirements_text = (
        req_block.find_parent("div").get_text("\n", strip=True)
        if req_block else ""
    )

    benefit_block = detail.find("h2", string=re.compile("Why you'll love"))
    benefits = (
        [
            li.get_text(strip=True)
            for li in benefit_block.find_parent("div").select("li")
        ]
        if benefit_block else []
    )

    return JobPosting(
        job_id=str(uuid.uuid4()),
        title=title,
        company_name=company_name,
        location=location,
        is_remote=work_mode and "remote" in work_mode.lower(),
        job_type=detect_job_type(work_mode),
        level=detect_level(title),
        description=description,
        requirements_text=requirements_text,
        requirements=JobRequirements(required_skills=skills),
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
