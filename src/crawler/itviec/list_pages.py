from bs4 import BeautifulSoup
from .fetcher import fetch_html

BASE = "https://itviec.com"

def extract_job_links(list_html: str) -> list[str]:
    soup = BeautifulSoup(list_html, "lxml")
    urls = []
    for a in soup.select("h3.title a"):
        href = a.get("href")
        if href:
            urls.append(BASE + href)
    return list(dict.fromkeys(urls))  # dedupe giữ thứ tự

def extract_next_page(list_html: str) -> str | None:
    soup = BeautifulSoup(list_html, "lxml")
    nxt = soup.select_one("a[rel='next']")
    if nxt and nxt.get("href"):
        href = nxt["href"]
        return href if href.startswith("http") else BASE + href
    return None

def crawl_list(start_url: str, max_pages: int = 50) -> list[str]:
    all_urls: list[str] = []
    url = start_url
    for _ in range(max_pages):
        html = fetch_html(url)
        all_urls.extend(extract_job_links(html))
        url = extract_next_page(html)
        if not url:
            break
    return list(dict.fromkeys(all_urls))
