import uuid
from datetime import datetime
from bs4 import BeautifulSoup
from .fetcher import fetch_html
from src.schemas.job import JobPosting, JobRequirements, JobType

def parse_job_detail(url: str) -> JobPosting:
    html = fetch_html(url)
    soup = BeautifulSoup(html, "lxml")

    # TODO: nếu selector sai, bạn inspect lại và sửa
    title = soup.select_one("h1.job-title").get_text(strip=True)
    company_name = soup.select_one(".company-name").get_text(strip=True)

    description_el = soup.select_one(".job_description")
    req_el = soup.select_one(".job_requirements")

    description = description_el.get_text("\n", strip=True) if description_el else ""
    requirements_text = req_el.get_text("\n", strip=True) if req_el else ""

    skills = [s.get_text(strip=True).lower() for s in soup.select(".skills a")]

    location_el = soup.select_one(".location")
    location = location_el.get_text(strip=True) if location_el else None

    return JobPosting(
        job_id=str(uuid.uuid4()),
        title=title,
        company_name=company_name,
        location=location,
        is_remote=False,
        job_type=JobType.FULL_TIME,
        level=None,
        description=description,
        requirements_text=requirements_text,
        requirements=JobRequirements(required_skills=skills),
        salary_min=None,
        salary_max=None,
        salary_currency="VND",
        salary_text=None,
        benefits=[],
        source="itviec",
        source_url=url,
        posted_date=None,
        crawled_at=datetime.now(),
        text_vector=None
    )
