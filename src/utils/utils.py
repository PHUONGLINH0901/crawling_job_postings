

import time
import random
import re
from datetime import datetime, timedelta
from urllib.parse import urlparse

from src.schemas.job import JobType, JobLevel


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
