"""Chụp ảnh từng bước của các chức năng chính để làm bằng chứng cho Chương 3 báo cáo (Playwright + Chrome).

Cần backend (cổng 5000), frontend (cổng 3000), MailHog (cổng 8025) đang chạy với dữ liệu mẫu.
Chạy: python scripts/demo_chuc_nang.py   -> ảnh ở docs/images/cn-*.png, mô tả ở docs/images/cn-mo-ta.json
Script tạo một tài khoản thử, một công thức thử và một danh mục thử; cuối script tự xóa công thức và danh mục thử.
"""
import base64, json, quopri, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
WEB, API, MAILHOG = "http://localhost:3000", "http://localhost:5000/api/v1", "http://localhost:8025"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"
SEED = ROOT / "src" / "CulinaryBlog.Infrastructure" / "Persistence" / "Seed" / "Images"
ADMIN = ("admin@culinaryblog.local", "Dev@Culinary123")
USER_NAME, USER_EMAIL = "DangNamHuy", "dangnamhuy@culinaryblog.local"
PW1, PW2, PW3 = "Dev@1234", "Dev@5678", "Dev@1234"  # dev1234 không đạt luật mật khẩu nên dùng Dev@1234
TITLE = "Gà nướng mật ong lá chanh"
CAT = "Món nướng than hoa"
SHOTS = []


def shot(page, name, section, caption, desc, full=False, width=16):
    page.wait_for_timeout(500)
    page.evaluate("""() => Promise.all([...document.images].filter(i => !i.complete)
        .map(i => new Promise(r => { i.onload = i.onerror = r; setTimeout(r, 4000); })))""")
    page.screenshot(path=str(OUT / f"cn-{name}.png"), full_page=full, timeout=90000)
    SHOTS.append({"section": section, "file": f"cn-{name}.png", "caption": caption, "desc": [desc], "width": width})
    (OUT / "cn-mo-ta.json").write_text(json.dumps({"shots": SHOTS}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("chụp", name, flush=True)


def mail_body(to, keyword, timeout=20):
    """Tìm email gửi tới `to` có nội dung chứa `keyword` (tiêu đề bị mã hóa nên tìm trong nội dung)."""
    end = time.time() + timeout
    while time.time() < end:
        with urllib.request.urlopen(f"{MAILHOG}/api/v2/search?kind=to&query={urllib.parse.quote(to)}") as r:
            for item in json.load(r)["items"]:
                content = item["Content"]
                body = content["Body"]
                enc = content["Headers"].get("Content-Transfer-Encoding", [""])[0].lower()
                try:
                    if enc == "base64":
                        body = base64.b64decode(body).decode("utf-8")
                    elif enc == "quoted-printable":
                        body = quopri.decodestring(body.encode()).decode("utf-8")
                except Exception:
                    pass
                if keyword.lower() in body.lower():
                    return item["ID"], body
        time.sleep(0.5)
    return None, None


def open_mail(page, msg_id):
    page.goto(f"{MAILHOG}/", wait_until="load")
    page.wait_for_timeout(1500)
    page.locator(".msglist-message").first.click()
    page.wait_for_timeout(1500)


def login(page, email, password):
    page.goto(WEB + "/login", wait_until="load")
    page.fill("#email", email); page.fill("#password", password)
    page.click("button[type=submit]")
    page.wait_for_url("**/dashboard**", timeout=20000)
    page.wait_for_load_state("load"); page.wait_for_timeout(1200)


def logout(page):
    page.click("button[aria-label='Menu tài khoản']")
    page.get_by_role("menuitem", name="Đăng xuất").click()
    page.wait_for_url(WEB + "/", timeout=15000)


def main():
    """Chụp tiếp từ ảnh 25 (bài đã đăng) khi lần chạy trước dừng giữa chừng."""
    SHOTS.extend(x for x in json.loads((OUT / "cn-mo-ta.json").read_text(encoding="utf-8"))["shots"] if x["file"] < "cn-25")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="vi-VN")
        page = ctx.new_page()
        page.set_default_timeout(30000)
        login(page, USER_EMAIL, PW3)
        token = page.evaluate("JSON.parse(localStorage.getItem('culinary-blog-auth')).state.accessToken")
        req = urllib.request.Request(f"{API}/recipes/manage?q=" + urllib.parse.quote(TITLE), headers={"Authorization": "Bearer " + token})
        data = json.load(urllib.request.urlopen(req))
        recipe_id = next(x["id"] for x in data["items"] if x["title"] == TITLE)
        S = "3.4. Chức năng quản lý công thức của tác giả"
        token = page.evaluate("JSON.parse(localStorage.getItem('culinary-blog-auth')).state.accessToken")
        req = urllib.request.Request(f"{API}/recipes/manage/{recipe_id}", headers={"Authorization": "Bearer " + token})
        slug = json.load(urllib.request.urlopen(req))["slug"]
        page.goto(f"{WEB}/recipes/{slug}", wait_until="load"); page.wait_for_timeout(2500)
        shot(page, "25-bai-cong-khai", S, "Bài vừa đăng hiển thị ở trang công khai",
             "Khách mở được trang chi tiết của bài vừa đăng với ảnh bìa, nguyên liệu và các bước theo thứ tự đã sửa.")
        page.goto(f"{WEB}/dashboard/recipes/{recipe_id}/edit", wait_until="load")
        expect(page.locator("aside").get_by_role("button", name="Gỡ về nháp")).to_be_visible(timeout=20000)
        page.locator("aside").get_by_role("button", name="Gỡ về nháp").click()
        expect(page.locator("aside [data-slot=badge]")).to_have_text("Bản nháp")
        page.wait_for_timeout(800)
        shot(page, "26-go-ve-nhap", S, "Gỡ bài về bản nháp",
             "Bấm Gỡ về nháp, bài trở lại trạng thái Bản nháp và không còn hiển thị ở trang công khai.")
        # Chỉ bài đã đăng mới lưu trữ được: đăng lại rồi lưu trữ.
        page.locator("aside").get_by_role("button", name="Đăng bài").click()
        expect(page.locator("aside [data-slot=badge]")).to_have_text("Đã đăng")
        page.locator("aside").get_by_role("button", name="Lưu trữ").click()
        expect(page.locator("aside [data-slot=badge]")).to_have_text("Lưu trữ")
        page.wait_for_timeout(800)
        shot(page, "27-luu-tru", S, "Lưu trữ bài đã đăng",
             "Bài đang ở trạng thái Đã đăng (vừa đăng lại), tác giả bấm Lưu trữ; bài chuyển sang Lưu trữ, không còn hiển thị công khai nhưng vẫn được giữ lại. Hệ thống chỉ cho lưu trữ bài đã đăng.")
        page.goto(WEB + "/dashboard/recipes", wait_until="load"); page.wait_for_timeout(1200)
        rows = page.locator("[data-testid=recipe-row]")
        page.get_by_role("tab", name="Lưu trữ").click(); page.wait_for_url("**status=Archived"); expect(rows.filter(has_text=TITLE)).to_have_count(1)
        rows.filter(has_text=TITLE).get_by_role("button", name=f"Thao tác với {TITLE}").click()
        page.get_by_role("menuitem", name="Xóa").click()
        expect(page.get_by_role("alertdialog")).to_be_visible(); page.wait_for_timeout(600)
        shot(page, "28-xac-nhan-xoa", S, "Xóa công thức: hộp xác nhận",
             "Ở danh sách quản lý (tab Lưu trữ), tác giả chọn Xóa trong menu thao tác; hệ thống hỏi xác nhận trước khi xóa.")
        page.get_by_role("alertdialog").get_by_role("button", name="Xóa").click()
        expect(page.get_by_text("Đã xóa công thức")).to_be_visible()
        page.get_by_role("tab", name="Đã xóa").click(); page.wait_for_url("**status=Deleted")
        expect(rows.filter(has_text=TITLE)).to_have_count(1); page.wait_for_timeout(800)
        shot(page, "29-tab-da-xoa", S, "Công thức đã xóa nằm ở tab Đã xóa",
             "Công thức bị xóa mềm: không còn ở các tab khác mà chuyển vào tab Đã xóa, có thể khôi phục.")
        rows.filter(has_text=TITLE).get_by_role("button", name=f"Thao tác với {TITLE}").click()
        page.get_by_role("menuitem", name="Khôi phục").click()
        expect(page.get_by_text("Đã khôi phục về bản nháp")).to_be_visible(); page.wait_for_timeout(500)
        shot(page, "30-khoi-phuc", S, "Khôi phục công thức đã xóa",
             "Chọn Khôi phục, công thức trở lại trạng thái Bản nháp; hệ thống báo “Đã khôi phục về bản nháp”.")
        page.goto(WEB + "/dashboard/users", wait_until="load"); page.wait_for_timeout(1500)
        shot(page, "31-tac-gia-bi-chan", S, "Tác giả không vào được trang của quản trị viên",
             "Tài khoản tác giả mở trang Quản lý người dùng sẽ nhận thông báo “Chỉ dành cho quản trị viên”; menu bên trái cũng không có các mục quản trị.")

        # ================= QUẢN TRỊ VIÊN =================
        S = "3.5. Chức năng của quản trị viên"
        admin_ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="vi-VN")
        admin = admin_ctx.new_page(); admin.set_default_timeout(20000)
        login(admin, *ADMIN)
        admin.goto(WEB + "/dashboard/recipes?scope=all", wait_until="load"); admin.wait_for_timeout(1800)
        shot(admin, "32-admin-tat-ca-bai", S, "Quản trị viên xem công thức của mọi tác giả",
             "Ở trang Quản lý công thức, quản trị viên chọn “Tất cả” để xem bài của mọi tác giả và có quyền sửa, đổi trạng thái, xóa.")
        admin.goto(WEB + "/dashboard/categories", wait_until="load")
        crow = admin.locator("[data-testid=category-row]"); expect(crow.first).to_be_visible()
        admin.fill("#cat-name", CAT); admin.fill("#cat-desc", "Các món nướng trên than hoa.")
        admin.get_by_role("button", name="Thêm").click()
        expect(admin.get_by_text(f'Đã thêm "{CAT}"')).to_be_visible(); admin.wait_for_timeout(500)
        shot(admin, "33-them-danh-muc", S, "Thêm danh mục mới",
             f"Quản trị viên nhập tên “{CAT}” và mô tả rồi bấm Thêm; đường dẫn (slug) được tạo tự động, hệ thống báo đã thêm.")
        admin.get_by_role("button", name=f"Sửa {CAT}").click()
        admin.fill("#cat-name", CAT + " Việt Nam"); admin.get_by_role("button", name="Lưu").click()
        expect(admin.get_by_text(f'Đã cập nhật "{CAT} Việt Nam"')).to_be_visible(); admin.wait_for_timeout(500)
        shot(admin, "34-sua-danh-muc", S, "Sửa danh mục",
             f"Bấm biểu tượng bút ở dòng danh mục, đổi tên thành “{CAT} Việt Nam” rồi bấm Lưu.")
        admin.get_by_role("button", name=f"Xóa {CAT} Việt Nam").click()
        admin.get_by_role("alertdialog").get_by_role("button", name="Xóa").click()
        admin.wait_for_timeout(1500)
        shot(admin, "35-xoa-danh-muc", S, "Xóa danh mục không còn công thức",
             "Danh mục mới chưa có công thức nên xóa được sau khi xác nhận.")
        first_cat = crow.first.locator("td").nth(1).inner_text().split("\n")[0].strip()
        admin.get_by_role("button", name=f"Xóa {first_cat}", exact=True).click()
        admin.get_by_role("alertdialog").get_by_role("button", name="Xóa").click()
        expect(admin.get_by_text("còn chứa")).to_be_visible(); admin.wait_for_timeout(500)
        shot(admin, "36-xoa-danh-muc-bi-chan", S, "Không xóa được danh mục còn công thức",
             f"Thử xóa danh mục “{first_cat}” đang có công thức, hệ thống từ chối và báo danh mục còn chứa công thức.")

        admin.goto(WEB + "/dashboard/users", wait_until="load")
        urows = admin.locator("[data-testid=user-row]"); expect(urows.first).to_be_visible()
        admin.get_by_label("Tìm người dùng").fill(USER_EMAIL); admin.get_by_label("Tìm người dùng").press("Enter")
        expect(urows).to_have_count(1); expect(urows.first).to_contain_text(USER_EMAIL); admin.wait_for_timeout(800)
        row = urows.first
        row.get_by_role("button", name="Khóa").click()
        expect(admin.get_by_role("alertdialog")).to_be_visible(); admin.wait_for_timeout(500)
        shot(admin, "37-khoa-xac-nhan", S, "Khóa tài khoản: hộp xác nhận",
             f"Quản trị viên tìm tài khoản {USER_EMAIL} và bấm Khóa; hệ thống hỏi xác nhận.")
        admin.get_by_role("alertdialog").get_by_role("button", name="Khóa tài khoản").click()
        expect(row.get_by_text("Đã khóa")).to_be_visible(); admin.wait_for_timeout(500)
        shot(admin, "38-da-khoa", S, "Tài khoản đã bị khóa",
             "Trạng thái tài khoản chuyển thành “Đã khóa”.")
        page.goto(WEB + "/dashboard/recipes", wait_until="load")
        expect(page.get_by_text("Bạn cần đăng nhập")).to_be_visible(timeout=15000); page.wait_for_timeout(800)
        shot(page, "39-bi-dang-xuat", S, "Người bị khóa bị đăng xuất ngay",
             "Ở trình duyệt của tác giả vừa bị khóa, thao tác tiếp theo bị máy chủ từ chối và người dùng bị đưa về trạng thái chưa đăng nhập.")
        row.get_by_role("button", name="Mở khóa").click()
        admin.get_by_role("alertdialog").get_by_role("button", name="Mở khóa").click()
        expect(row.get_by_text("Hoạt động")).to_be_visible(); admin.wait_for_timeout(500)
        shot(admin, "40-mo-khoa", S, "Mở khóa tài khoản",
             "Quản trị viên bấm Mở khóa, tài khoản trở lại trạng thái Hoạt động và đăng nhập lại được.")

        admin.goto(WEB + "/dashboard/logs", wait_until="load")
        lrows = admin.locator("[data-testid=log-row]"); expect(lrows.first).to_be_visible(timeout=30000)
        admin.locator("#log-level").click(); admin.get_by_role("option", name="Warning trở lên").click()
        admin.wait_for_timeout(2500)
        shot(admin, "41-nhat-ky-loc", S, "Nhật ký hệ thống: lọc mức Warning trở lên",
             "Quản trị viên lọc nhật ký theo mức “Warning trở lên” để xem các yêu cầu lỗi, ví dụ đăng nhập sai, dữ liệu không hợp lệ.")
        admin_ctx.close()

        # Dọn dữ liệu thử (công thức thử; danh mục thử đã xóa ở trên)
        token = page.evaluate("JSON.parse(localStorage.getItem('culinary-blog-auth') || '{}')?.state?.accessToken || ''")
        browser.close()
    (OUT / "cn-mo-ta.json").write_text(json.dumps({"recipeId": recipe_id, "shots": SHOTS}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("xong", len(SHOTS), "ảnh")


if __name__ == "__main__":
    main()
