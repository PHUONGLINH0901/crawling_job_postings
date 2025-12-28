from playwright.sync_api import sync_playwright
import json
import os

COOKIE_PATH = "src/crawler/itviec/cookies.json"

with open(COOKIE_PATH, "r", encoding="utf-8") as f:
    cookies = json.load(f)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context()
    context.add_cookies(cookies)

    page = context.new_page()
    page.goto("https://itviec.com", timeout=60000)
    page.wait_for_timeout(5000)

    input("👉 Trang đã mở. Nếu CHƯA login → cookie DIE. Nhấn Enter để thoát")
    browser.close()
