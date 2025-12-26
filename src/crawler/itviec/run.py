import time
import requests
from .list_pages import crawl_list
from .detail_page import parse_job_detail
from src.repositories.job_repo import save_job  # bạn đã/ sẽ có

def run(start_url: str, max_pages: int = 50, sleep_sec: float = 1.5):
    urls = crawl_list(start_url, max_pages=max_pages)
    print("Total URLs:", len(urls))

    ok = 0
    fail = 0

    for url in urls:
        try:
            job = parse_job_detail(url)
            save_job(job)  # upsert
            ok += 1
            print("✅", ok, job.title)
            time.sleep(sleep_sec)
        except Exception as e:
            fail += 1
            print("❌", fail, url, e)

if __name__ == "__main__":
    run("https://itviec.com/it-jobs/python", max_pages=200)
