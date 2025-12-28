# -*- coding: utf-8 -*-
import json
import re
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup


def clean_cookies(cookies):
    cleaned_cookies = []
    allowed_samesite = ["Strict", "Lax", "None"]

    for c in cookies:
        nc = {
            "name": c.get("name"),
            "value": c.get("value"),
            "domain": c.get("domain"),
            "path": c.get("path", "/"),
            "secure": c.get("secure", True),
            "httpOnly": c.get("httpOnly", False),
        }

        ss = c.get("sameSite", "Lax")
        if ss is None or ss not in allowed_samesite:
            nc["sameSite"] = "None" if nc["secure"] else "Lax"
        else:
            nc["sameSite"] = ss

        if "expires" in c and isinstance(c["expires"], (int, float)):
            nc["expires"] = c["expires"]

        cleaned_cookies.append(nc)

    return cleaned_cookies


def parse_salary_range(text: str):
    """Tách lương tối thiểu / tối đa từ chuỗi, ví dụ '500 - 1,000 USD'."""
    nums = re.findall(r"[\d,.]+", text)
    nums = [int(n.replace(",", "").replace(".", "")) for n in nums]

    if not nums:
        return None, None

    if len(nums) == 1:
        return nums[0], nums[0]

    min_sal, max_sal = nums[0], nums[1]
    if min_sal > max_sal:
        min_sal, max_sal = max_sal, min_sal
    return min_sal, max_sal


def open_with_cookies(test_url: str):
    """Mở trang với cookie có sẵn, sau đó đọc span.ips-2.fw-500 để lấy lương."""
    # 1. Đọc cookies
    try:
        with open("cookies.json", "r", encoding="utf-8") as f:
            raw_cookies = json.load(f)
        manual_cookies = clean_cookies(raw_cookies)
        print(f"✅ Đọc {len(manual_cookies)} cookies từ cookies.json")
    except Exception as e:
        print(f"❌ Lỗi đọc file cookies.json: {e}")
        return

    # 2. Mở Playwright với context gắn cookie
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)

        my_ua = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        )
        context = browser.new_context(user_agent=my_ua)
        context.add_cookies(manual_cookies)

        page = context.new_page()

        page.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

        print(f"🔍 Đang mở: {test_url}")
        page.goto(test_url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(5000)

        # 3. Dùng BeautifulSoup để lấy span.ips-2.fw-500
        html = page.content()
        soup = BeautifulSoup(html, "html.parser")

        salary_tag = soup.select_one("span.ips-2.fw-500")
        if salary_tag:
            raw_salary = salary_tag.get_text(strip=True)
            min_salary, max_salary = parse_salary_range(raw_salary)

            print("💰 Lương raw: ", raw_salary)
            print("➡ Lương tối thiểu:", min_salary)
            print("➡ Lương tối đa  :", max_salary)
        else:
            print("⚠️ Không tìm thấy span.ips-2.fw-500 – cần kiểm tra lại HTML thực tế.")

        print("⏸️ Trang đang mở, kiểm tra xem đã login chưa...")
        input("Nhấn Enter để đóng browser... ")
        browser.close()


if __name__ == "__main__":
    open_with_cookies(
        "https://itviec.com/it-jobs/expert-it-business-analyst-techcom-life-techcombank-0359?lab_feature=preview_jd_page"
    )
