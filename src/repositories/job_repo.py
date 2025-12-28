import json
from src.config.db_connect import get_conn


SQL_UPSERT = """
INSERT INTO job_postings (
  job_id,
  title,
  company_name,
  location,
  is_remote,
  job_type,
  position,
  job_domain,
  level,
  description,
  requirements_text,
  requirements,
  salary_min,
  salary_max,
  salary_currency,
  salary_text,
  benefits,
  source,
  source_url,
  posted_date,
  crawled_at,
  text_vector
)
VALUES (
  %(job_id)s,
  %(title)s,
  %(company_name)s,
  %(location)s,
  %(is_remote)s,
  %(job_type)s,
  %(position)s,
  %(job_domain)s,
  %(level)s,
  %(description)s,
  %(requirements_text)s,
  %(requirements)s,
  %(salary_min)s,
  %(salary_max)s,
  %(salary_currency)s,
  %(salary_text)s,
  %(benefits)s,
  %(source)s,
  %(source_url)s,
  %(posted_date)s,
  %(crawled_at)s,
  %(text_vector)s
)
ON DUPLICATE KEY UPDATE
  title=VALUES(title),
  company_name=VALUES(company_name),
  location=VALUES(location),
  is_remote=VALUES(is_remote),
  job_type=VALUES(job_type),
  position=VALUES(position),
  job_domain=VALUES(job_domain),
  level=VALUES(level),
  description=VALUES(description),
  requirements_text=VALUES(requirements_text),
  requirements=VALUES(requirements),
  salary_min=VALUES(salary_min),
  salary_max=VALUES(salary_max),
  salary_currency=VALUES(salary_currency),
  salary_text=VALUES(salary_text),
  benefits=VALUES(benefits),
  posted_date=VALUES(posted_date),
  crawled_at=VALUES(crawled_at),
  text_vector=VALUES(text_vector);
"""


def job_exists(source: str, source_url: str) -> bool:
    """
    Kiểm tra job đã tồn tại theo UNIQUE KEY (source, source_url)
    """
    conn = get_conn()
    try:
        cur = conn.cursor()
        sql = """
        SELECT 1
        FROM job_postings
        WHERE source = %s AND source_url = %s
        LIMIT 1
        """
        cur.execute(sql, (source, source_url))
        return cur.fetchone() is not None
    finally:
        cur.close()
        conn.close()


def save_job(job_model) -> None:
    """
    Lưu 1 JobPosting vào MySQL.
    Nếu (source, source_url) đã tồn tại -> SKIP
    """
    d = job_model.model_dump()

    source = d.get("source")
    source_url = d.get("source_url")

    # ===== SKIP NẾU ĐÃ TỒN TẠI =====
    if source and source_url and job_exists(source, source_url):
        print(f"⏭️ Skip (exists): {source_url}")
        return

    # ===== ENUM -> STRING =====
    d["job_type"] = (
        d["job_type"].value
        if hasattr(d.get("job_type"), "value")
        else d.get("job_type")
    )

    if d.get("level") is not None:
        d["level"] = (
            d["level"].value
            if hasattr(d.get("level"), "value")
            else d.get("level")
        )

    # ===== BOOL -> INT (MySQL TINYINT) =====
    d["is_remote"] = 1 if d.get("is_remote") else 0

    # ===== JSON FIELDS =====
    d["requirements"] = json.dumps(
        d["requirements"], ensure_ascii=False
    )

    d["benefits"] = (
        json.dumps(d["benefits"], ensure_ascii=False)
        if d.get("benefits") is not None
        else None
    )

    d["job_domain"] = (
        json.dumps(d["job_domain"], ensure_ascii=False)
        if d.get("job_domain") is not None
        else None
    )

    if d.get("text_vector") is not None:
        d["text_vector"] = json.dumps(
            d["text_vector"], ensure_ascii=False
        )

    # ===== INSERT / UPDATE =====
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(SQL_UPSERT, d)
        conn.commit()
        print(f"✅ Saved: {d.get('title')}")
    finally:
        cur.close()
        conn.close()
