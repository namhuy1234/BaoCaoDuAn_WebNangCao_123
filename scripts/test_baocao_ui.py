"""Kiểm thử phần bổ sung cuối kỳ: ảnh món ăn mẫu, trang quản lý danh mục (Admin), JSON-LD, sitemap.xml, robots.txt.

Cần backend (5000) và frontend (3000) đang chạy với dữ liệu mẫu. Chạy: python scripts/test_baocao_ui.py
"""
import json
import secrets
import sys
import urllib.request

from playwright.sync_api import expect, sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
WEB, API = "http://localhost:3000", "http://localhost:5000"
results = []


def check(name, ok, info=""):
    results.append(bool(ok))
    print(("DAT " if ok else "LOI ") + name + (f"  ({info})" if info != "" else ""))


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        data = r.read()
        ctype = r.headers.get("Content-Type", "")
        return r.status, (data if ctype.startswith("image/") else data.decode("utf-8")), ctype


# ----- Ảnh dữ liệu mẫu
_, body, _ = get(API + "/api/v1/categories")
cats = json.loads(body)
check("Mọi danh mục đều có ảnh", cats and all(c["imageUrl"] for c in cats), f"{sum(1 for c in cats if c['imageUrl'])}/{len(cats)}")
_, body, _ = get(API + "/api/v1/recipes?pageSize=50")
items = json.loads(body)["items"]
check("Công thức công khai đều có ảnh bìa", items and all(r["primaryImageUrl"] for r in items), f"{sum(1 for r in items if r['primaryImageUrl'])}/{len(items)}")
u = items[0]["primaryImageUrl"]
status, _, ctype = get(u if u.startswith("http") else API + u)
check("Ảnh món ăn tải được từ máy chủ", status == 200 and ctype.startswith("image/jpeg"), ctype)

# ----- SEO
_, html, _ = get(f"{WEB}/recipes/{items[0]['slug']}")
start = html.find('<script type="application/ld+json">')
data = json.loads(html[start + 35: html.find("</script>", start)]) if start >= 0 else {}
check("Trang chi tiết có JSON-LD Schema.org Recipe", data.get("@type") == "Recipe" and data.get("recipeIngredient") and data.get("image"), data.get("name"))
_, xml, ctype = get(WEB + "/sitemap.xml")
check("sitemap.xml có trang chủ, danh mục và công thức", "<urlset" in xml and "/categories/" in xml and f"/recipes/{items[0]['slug']}" in xml,
      f"{xml.count('<url>')} URL")
_, robots, _ = get(WEB + "/robots.txt")
check("robots.txt chặn trang quản lý và trỏ tới sitemap", "Disallow: /dashboard" in robots and "Sitemap:" in robots)

# ----- Trang quản lý danh mục
name = "Danh mục thử " + secrets.token_hex(3)
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto(WEB + "/login", wait_until="networkidle")
    page.fill("#email", "author1@culinaryblog.local"); page.fill("#password", "Dev@Culinary123")
    page.get_by_role("button", name="Đăng nhập").click(); page.wait_for_url("**/dashboard")
    check("Tác giả không thấy mục Danh mục trong menu quản lý",
          page.get_by_role("navigation").get_by_role("link", name="Danh mục", exact=True).count() <= 1)
    page.goto(WEB + "/dashboard/categories", wait_until="networkidle")
    check("Tác giả mở trang quản lý danh mục bị chặn", page.get_by_text("Chỉ dành cho quản trị viên").is_visible())
    page.context.clear_cookies(); page.evaluate("localStorage.clear()")

    page.goto(WEB + "/login", wait_until="networkidle")
    page.fill("#email", "admin@culinaryblog.local"); page.fill("#password", "Dev@Culinary123")
    page.get_by_role("button", name="Đăng nhập").click(); page.wait_for_url("**/dashboard")
    page.goto(WEB + "/dashboard/categories", wait_until="networkidle")
    rows = page.locator("[data-testid=category-row]")
    expect(rows.first).to_be_visible()
    before = rows.count()
    check("Admin thấy danh sách danh mục kèm ảnh", before >= 24 and page.locator("[data-testid=category-row] img").count() >= 24, before)

    page.fill("#cat-name", "a"); page.get_by_role("button", name="Thêm").click()
    check("Tên quá ngắn bị báo lỗi ngay", page.get_by_role("alert").filter(has_text="2 đến 50").is_visible())
    page.fill("#cat-name", name); page.fill("#cat-desc", "Tạo từ kiểm thử báo cáo")
    page.get_by_role("button", name="Thêm").click()
    expect(page.get_by_text(f'Đã thêm "{name}"')).to_be_visible()
    expect(rows).to_have_count(before + 1)
    check("Thêm danh mục mới", True)

    page.get_by_role("button", name=f"Sửa {name}").click()
    page.fill("#cat-name", name + " đã sửa"); page.get_by_role("button", name="Lưu").click()
    expect(page.get_by_text(f'Đã cập nhật "{name} đã sửa"')).to_be_visible()
    check("Sửa tên danh mục", True)

    page.get_by_role("button", name=f"Xóa {name} đã sửa").click()
    page.get_by_role("alertdialog").get_by_role("button", name="Xóa").click()
    expect(rows).to_have_count(before)
    check("Xóa danh mục trống", True)

    page.get_by_role("button", name=f"Xóa {cats[0]['name']}", exact=True).click()
    page.get_by_role("alertdialog").get_by_role("button", name="Xóa").click()
    expect(page.get_by_text("còn chứa")).to_be_visible()
    check("Không xóa được danh mục còn công thức (409)", rows.count() == before)
    browser.close()

print(f"\nTong: {sum(results)}/{len(results)} dat")
sys.exit(0 if all(results) else 1)
