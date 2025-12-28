from enum import Enum
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field


# ================= ENUMS =================
class JobLevel(str, Enum):
    INTERN = "intern"
    FRESHER = "fresher"
    JUNIOR = "junior"
    MIDDLE = "middle"
    SENIOR = "senior"
    LEAD = "lead"
    MANAGER = "manager"


class JobType(str, Enum):
    FULL_TIME = "full-time"
    PART_TIME = "part-time"
    CONTRACT = "contract"
    REMOTE = "remote"
    HYBRID = "hybrid"


# ================= REQUIREMENTS (JSON) =================
class JobRequirements(BaseModel):
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)

    experience_years_min: Optional[int] = None
    experience_years_max: Optional[int] = None

    education_level: Optional[str] = None
    certifications: List[str] = Field(default_factory=list)


# ================= MAIN MODEL =================
class JobPosting(BaseModel):

    # ===== IDENTIFICATION =====
    job_id: str

    # ===== BASIC INFO =====
    title: str
    company_name: str

    # ===== LOCATION =====
    location: Optional[str] = None
    is_remote: bool = False

    # ===== JOB INFO =====
    job_type: JobType

    # 🔥 NEW FIELDS (MATCH DB)
    position: Optional[str] = None          # VD: Backend Developer
    job_domain: List[str] = Field(default_factory=list)

    level: Optional[JobLevel] = None

    # ===== CONTENT =====
    description: str
    requirements_text: str

    # ===== REQUIREMENTS (JSON) =====
    requirements: JobRequirements

    # ===== SALARY =====
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_currency: str = "VND"
    salary_text: Optional[str] = None

    # ===== BENEFITS (JSON) =====
    benefits: List[str] = Field(default_factory=list)

    # ===== METADATA =====
    source: str
    source_url: Optional[str] = None
    posted_date: Optional[datetime] = None
    crawled_at: datetime

    # ===== VECTOR / ML =====
    text_vector: Optional[List[float]] = None
