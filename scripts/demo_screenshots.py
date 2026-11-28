"""Chụp ảnh demo sản phẩm cho báo cáo cuối kỳ (Playwright + Chrome).

Cần backend (cổng 5000), frontend (cổng 3000) và MailHog đang chạy với dữ liệu mẫu đã có ảnh.
Chạy: python scripts/demo_screenshots.py   -> ảnh lưu ở docs/images/bc-*.png
"""
import json
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
WEB, API = "http://localhost:3000", "http://localhost:5000"
OUT = Path(__file__).resolve().parent.parent / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)
ADMIN = ("admin@culinaryblog.local", "Dev@Culinary123")


def api(path):
    with urllib.request.urlopen(API + "/api/v1" + path, timeout=30) as r:
        return json.loads(r.read())


def shot(page, name, full=False):
    page.wait_for_timeout(600)
    # Chờ ảnh trong khung nhìn tải xong để ảnh chụp không bị ô trống.
    page.evaluate("""() => Promise.all([...document.images].filter(i => !i.complete)
        .map(i => new Promise(r => { i.onload = i.onerror = r; setTimeout(r, 4000); })))""")
    page.screenshot(path=str(OUT / f"bc-{name}.png"), full_page=full)
    print("chup", name)


def main():
    pho = next(r for r in api("/recipes/search?q=pho&pageSize=10")["items"] if r["primaryImageUrl"])
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="vi-VN")

        # ----- Trang công khai
        page.goto(WEB + "/", wait_until="networkidle"); shot(page, "01-trang-chu")
        page.goto(WEB + "/recipes", wait_until="networkidle"); shot(page, "02-danh-sach-cong-thuc")
        page.goto(WEB + "/categories", wait_until="networkidle"); shot(page, "03-danh-muc")
        page.goto(WEB + "/categories/pho-va-bun", wait_until="networkidle"); shot(page, "04-chi-tiet-danh-muc")
        page.goto(f"{WEB}/recipes/{pho['slug']}", wait_until="networkidle"); shot(page, "05-chi-tiet-cong-thuc")
        page.mouse.wheel(0, 900); shot(page, "06-nguyen-lieu-cac-buoc")
        page.goto(WEB + "/recipes/search?q=bun", wait_until="networkidle"); shot(page, "07-tim-kiem")

        # ----- Tài khoản
        page.goto(WEB + "/register", wait_until="networkidle"); shot(page, "08-dang-ky")
        page.goto(WEB + "/forgot-password", wait_until="networkidle"); shot(page, "09-quen-mat-khau")
        page.goto(WEB + "/login", wait_until="networkidle")
        page.fill("#email", ADMIN[0]); page.fill("#password", "sai-mat-khau")
        page.get_by_role("button", name="Đăng nhập").last.click()
        page.wait_for_timeout(1500); shot(page, "10-dang-nhap-sai")
        page.fill("#password", ADMIN[1])
        page.get_by_role("button", name="Đăng nhập").last.click()
        page.wait_for_url("**/dashboard**", timeout=20000)

        # ----- Trang quản lý
        page.goto(WEB + "/dashboard", wait_until="networkidle"); shot(page, "11-tong-quan")
        page.goto(WEB + "/dashboard/recipes?scope=all", wait_until="networkidle"); shot(page, "12-quan-ly-cong-thuc")
        page.goto(WEB + "/dashboard/recipes/new", wait_until="networkidle"); shot(page, "13-viet-cong-thuc")
        page.goto(f"{WEB}/dashboard/recipes/{pho['id']}/edit", wait_until="networkidle")
        expect(page.get_by_text("Ảnh món ăn", exact=True)).to_be_visible(timeout=15000)
        shot(page, "14-sua-cong-thuc-anh-trang-thai")
        page.goto(WEB + "/dashboard/categories", wait_until="networkidle"); shot(page, "15-quan-ly-danh-muc")
        page.goto(WEB + "/dashboard/users", wait_until="networkidle"); shot(page, "16-nguoi-dung")
        page.goto(WEB + "/dashboard/logs", wait_until="networkidle"); shot(page, "17-nhat-ky-he-thong")
        page.goto(WEB + "/dashboard/profile", wait_until="networkidle"); shot(page, "18-ho-so")

        # ----- Điện thoại
        mobile = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, locale="vi-VN")
        mobile.goto(WEB + "/", wait_until="networkidle"); shot(mobile, "19-dien-thoai")

        # ----- Tài liệu API và hộp thư thử nghiệm
        page.goto(API + "/scalar/v1", wait_until="networkidle"); page.wait_for_timeout(2500); shot(page, "20-tai-lieu-api")
        # Email quên mật khẩu đi qua hàng đợi Hangfire rồi tới MailHog.
        urllib.request.urlopen(urllib.request.Request("http://localhost:8025/api/v1/messages", method="DELETE"), timeout=10)
        req = urllib.request.Request(API + "/api/v1/auth/forgot-password", data=json.dumps({"email": ADMIN[0]}).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=30)
        page.wait_for_timeout(5000)
        page.goto("http://localhost:8025", wait_until="networkidle"); shot(page, "21-mailhog")

        # ----- Hạ tầng cuối kỳ: MinIO, Hangfire, Jaeger, /metrics, sitemap
        page.goto("http://localhost:9001/login", wait_until="networkidle")
        page.fill("#accessKey", "culinary"); page.fill("#secretKey", "culinary_dev_only")
        page.locator("button[type=submit]").click()
        page.wait_for_timeout(3000)
        page.goto("http://localhost:9001/browser/culinary/cmVjaXBlcy8=", wait_until="networkidle"); page.wait_for_timeout(2500)
        shot(page, "22-minio-bucket")
        page.goto(API + "/hangfire/jobs/succeeded", wait_until="networkidle"); shot(page, "23-hangfire-job-thanh-cong")
        page.goto(API + "/hangfire/recurring", wait_until="networkidle"); shot(page, "24-hangfire-dinh-ky")
        page.goto("http://localhost:16686/search?service=CulinaryBlog.API&operation=GET%20%2Fapi%2Fv%7Bversion%3AapiVersion%7D%2Frecipes%2F%7Bslug%7D&limit=20&lookback=1h",
                  wait_until="networkidle"); page.wait_for_timeout(2500)
        shot(page, "25-jaeger-danh-sach-trace")
        # Mở trace chậm nhất (lần đọc không trúng cache nên có các span câu lệnh SQL).
        traces = json.loads(urllib.request.urlopen(
            "http://localhost:16686/api/traces?service=CulinaryBlog.API&limit=50&lookback=1h", timeout=60).read())["data"]
        slowest = max(traces, key=lambda t: len(t["spans"]))
        page.goto(f"http://localhost:16686/trace/{slowest['traceID']}", wait_until="networkidle"); page.wait_for_timeout(2500)
        shot(page, "26-jaeger-chi-tiet-trace")
        page.goto(API + "/metrics", wait_until="networkidle")
        # /metrics rất dài: chỉ giữ lại các dòng chỉ số nghiệp vụ culinary_* và số request HTTP để dễ đọc trên ảnh.
        page.evaluate("""() => { const pre = document.querySelector('pre') || document.body;
            const nl = String.fromCharCode(10);
            const keep = pre.innerText.split(nl).filter(l => /culinary_|^# (HELP|TYPE) culinary|http_server_request_duration_seconds_count/.test(l));
            pre.innerText = keep.slice(0, 45).join(nl); }""")
        shot(page, "27-metrics")
        page.goto(API + "/sitemap.xml", wait_until="networkidle"); shot(page, "28-sitemap")
        browser.close()


if __name__ == "__main__":
    main()
