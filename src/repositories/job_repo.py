import json
from src.config.db_connect import get_conn


SQL_UPSERT = """
INSERT INTO job_postings (
  job_id, title, company_name, location, is_remote, job_type, level,
  description, requirements_text, requirements,
  salary_min, salary_max, salary_currency, salary_text,
  benefits, source, source_url, posted_date, crawled_at, text_vector
)
VALUES (
  %(job_id)s, %(title)s, %(company_name)s, %(location)s, %(is_remote)s, %(job_type)s, %(level)s,
  %(description)s, %(requirements_text)s, %(requirements)s,
  %(salary_min)s, %(salary_max)s, %(salary_currency)s, %(salary_text)s,
  %(benefits)s, %(source)s, %(source_url)s, %(posted_date)s, %(crawled_at)s, %(text_vector)s
)
ON DUPLICATE KEY UPDATE
  title=VALUES(title),
  company_name=VALUES(company_name),
  location=VALUES(location),
  is_remote=VALUES(is_remote),
  job_type=VALUES(job_type),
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


def job_exists(title: str, company_name: str) -> bool:
    """
    Kiểm tra job đã tồn tại theo (title, company_name) hay chưa
    """
    conn = get_conn()
    try:
        cur = conn.cursor()
        sql = """
        SELECT 1
        FROM job_postings
        WHERE title = %s AND company_name = %s
        LIMIT 1
        """
        cur.execute(sql, (title, company_name))
        return cur.fetchone() is not None
    finally:
        cur.close()
        conn.close()


def save_job(job_model) -> None:
    """
    Lưu 1 JobPosting vào MySQL.
    Nếu (title, company_name) đã tồn tại -> BỎ QUA
    """
    d = job_model.model_dump()

    title = d.get("title")
    company_name = d.get("company_name")

    # ===== SKIP NẾU ĐÃ TỒN TẠI =====
    if title and company_name and job_exists(title, company_name):
        print(f"⏭️ Skip (exists): {title} @ {company_name}")
        return

    # ===== ENUM -> STRING =====
    d["job_type"] = (
        d["job_type"].value
        if hasattr(d["job_type"], "value")
        else str(d["job_type"])
    )

    if d.get("level") is not None:
        d["level"] = (
            d["level"].value
            if hasattr(d["level"], "value")
            else str(d["level"])
        )

    # ===== JSON FIELDS =====
    d["requirements"] = json.dumps(
        d["requirements"], ensure_ascii=False
    )
    d["benefits"] = json.dumps(
        d.get("benefits", []), ensure_ascii=False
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
    finally:
        cur.close()
        conn.close()
