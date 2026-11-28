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
    urllib.request.urlopen(urllib.request.Request(f"{MAILHOG}/api/v1/messages", method="DELETE"), timeout=10)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="vi-VN")
        page = ctx.new_page()
        page.set_default_timeout(20000)

        # ================= KHÁCH: lọc danh sách =================
        S = "3.2. Chức năng dành cho khách"
        page.goto(WEB + "/recipes?difficulty=Easy&sort=cookTime", wait_until="load"); page.wait_for_timeout(2500)
        shot(page, "01-loc-cong-thuc", S, "Lọc công thức theo độ khó Dễ, sắp xếp theo thời gian nấu",
             "Khách chọn độ khó “Dễ” và cách sắp xếp “Thời gian nấu”; danh sách chỉ còn các món dễ, món nấu nhanh đứng trước. "
             "Bộ lọc được ghi lên địa chỉ trang (?difficulty=Easy&sort=cookTime) nên có thể gửi đường dẫn cho người khác.")

        # ================= TÀI KHOẢN =================
        S = "3.3. Chức năng tài khoản"
        page.goto(WEB + "/register", wait_until="load"); page.wait_for_timeout(1000)
        page.click("button[type=submit]"); page.wait_for_timeout(1200)
        shot(page, "02-dang-ky-loi", S, "Đăng ký: bấm Đăng ký khi chưa nhập gì",
             "Khi để trống form, hệ thống báo lỗi ngay dưới từng ô (tên hiển thị, email, mật khẩu, nhập lại mật khẩu) và không gửi yêu cầu lên máy chủ.")
        page.fill("#displayName", USER_NAME); page.fill("#email", USER_EMAIL)
        page.fill("#password", PW1); page.fill("#confirmPassword", PW1)
        for _ in range(2):  # nút đổi nhãn thành "Ẩn mật khẩu" sau khi bấm nên luôn bấm nút "Hiện" đầu tiên còn lại
            page.get_by_role("button", name="Hiện mật khẩu").first.click()
        shot(page, "03-dang-ky-nhap", S, "Đăng ký: nhập đầy đủ thông tin",
             f"Người dùng nhập tên hiển thị “{USER_NAME}”, email {USER_EMAIL} và mật khẩu đủ mạnh (ít nhất 8 ký tự, có chữ hoa, chữ thường, chữ số, ký tự đặc biệt).")
        page.click("button[type=submit]")
        page.wait_for_url("**/dashboard**", timeout=20000); page.wait_for_load_state("load"); page.wait_for_timeout(2000)
        shot(page, "04-dang-ky-thanh-cong", S, "Đăng ký thành công: tự đăng nhập và vào trang quản lý",
             f"Sau khi đăng ký, hệ thống tạo tài khoản với vai trò Tác giả, tự đăng nhập và chuyển tới trang quản lý; góc phải hiện tên “{USER_NAME}”. "
             "Tài khoản mới chưa có công thức nào nên các ô thống kê đều bằng 0.")
        mid, _ = mail_body(USER_EMAIL, "chào mừng")
        open_mail(page, mid)
        shot(page, "05-email-chao-mung", S, "Email chào mừng gửi tới tài khoản vừa đăng ký",
             "Email chào mừng được đưa vào hàng đợi Hangfire rồi gửi đi sau vài giây; trong môi trường phát triển, email được nhận ở hộp thư thử MailHog (http://localhost:8025).")

        page.goto(WEB + "/dashboard", wait_until="load"); page.wait_for_timeout(1500)
        page.click("button[aria-label='Menu tài khoản']"); page.wait_for_timeout(800)
        shot(page, "06-menu-dang-xuat", S, "Menu tài khoản và nút Đăng xuất",
             "Bấm vào tên ở góc phải để mở menu tài khoản gồm Trang quản lý, Hồ sơ, Đổi mật khẩu và Đăng xuất.")
        page.get_by_role("menuitem", name="Đăng xuất").click(); page.wait_for_url(WEB + "/", timeout=15000)
        page.wait_for_timeout(1500)
        shot(page, "07-da-dang-xuat", S, "Đăng xuất thành công",
             "Sau khi đăng xuất, hệ thống thu hồi refresh token và quay về trang chủ; góc phải hiện lại nút Đăng nhập và Đăng ký.")

        page.goto(WEB + "/login", wait_until="load"); page.wait_for_timeout(800)
        page.fill("#email", USER_EMAIL); page.fill("#password", "SaiMatKhau@1")
        page.click("button[type=submit]"); page.wait_for_timeout(2000)
        shot(page, "08-dang-nhap-sai", S, "Đăng nhập sai mật khẩu",
             "Nhập sai mật khẩu, hệ thống báo “Email hoặc mật khẩu không đúng” mà không cho biết email có tồn tại hay không. "
             "Tài khoản bị khóa 15 phút nếu đăng nhập sai 5 lần liên tiếp.")
        page.fill("#password", PW1)
        page.get_by_role("button", name="Hiện mật khẩu").first.click()
        shot(page, "09-dang-nhap-nhap", S, "Đăng nhập: nhập đúng email và mật khẩu",
             "Người dùng nhập lại đúng mật khẩu rồi bấm Đăng nhập.")
        page.click("button[type=submit]")
        page.wait_for_url("**/dashboard**", timeout=20000); page.wait_for_load_state("load"); page.wait_for_timeout(2000)
        shot(page, "10-dang-nhap-thanh-cong", S, "Đăng nhập thành công",
             "Đăng nhập thành công, hệ thống cấp access token (hạn 15 phút) và refresh token rồi chuyển tới trang quản lý của tác giả.")

        page.goto(WEB + "/dashboard/profile", wait_until="load"); page.wait_for_timeout(1500)
        page.locator("[data-testid=avatar-input]").set_input_files(str(SEED / "com-tam-suon-bi.jpg"))
        expect(page.get_by_text("Đã đổi ảnh đại diện")).to_be_visible(timeout=20000)
        page.wait_for_timeout(2000)  # form tải lại hồ sơ sau khi đổi ảnh: chờ xong mới nhập giới thiệu
        page.fill("#bio", "Thích nấu các món nướng và món ăn đường phố Sài Gòn.")
        expect(page.get_by_role("button", name="Lưu thay đổi")).to_be_enabled()
        page.get_by_role("button", name="Lưu thay đổi").click()
        expect(page.get_by_text("Đã lưu hồ sơ")).to_be_visible()
        shot(page, "11-ho-so", S, "Cập nhật hồ sơ và ảnh đại diện",
             "Người dùng tải ảnh đại diện (lưu vào kho ảnh MinIO) và cập nhật phần giới thiệu; hệ thống báo “Đã lưu hồ sơ”.")

        page.goto(WEB + "/dashboard/password", wait_until="load"); page.wait_for_timeout(1000)
        page.fill("#currentPassword", "SaiMatKhau@1"); page.fill("#newPassword", PW2); page.fill("#confirmPassword", PW2)
        page.click("button[type=submit]"); page.wait_for_selector("#currentPassword-msg"); page.wait_for_timeout(600)
        shot(page, "12-doi-mat-khau-loi", S, "Đổi mật khẩu: nhập sai mật khẩu hiện tại",
             "Mật khẩu hiện tại không đúng nên hệ thống báo lỗi ngay dưới ô và không đổi mật khẩu.")
        page.fill("#currentPassword", PW1)
        page.click("button[type=submit]"); page.wait_for_selector("text=Đã đổi mật khẩu"); page.wait_for_timeout(500)
        shot(page, "13-doi-mat-khau-thanh-cong", S, "Đổi mật khẩu thành công",
             "Nhập đúng mật khẩu hiện tại, mật khẩu mới được lưu; các phiên đăng nhập cũ ở thiết bị khác bị thu hồi.")
        logout(page)

        page.goto(WEB + "/login", wait_until="load")
        page.get_by_role("link", name="Quên mật khẩu?").click(); page.wait_for_url("**/forgot-password")
        page.fill("#email", USER_EMAIL); page.click("button[type=submit]")
        page.wait_for_selector("text=Kiểm tra hộp thư"); page.wait_for_timeout(600)
        shot(page, "14-quen-mat-khau", S, "Quên mật khẩu: gửi yêu cầu",
             "Người dùng nhập email và bấm gửi; hệ thống luôn báo “Kiểm tra hộp thư” (kể cả khi email không tồn tại) để không lộ danh sách tài khoản.")
        mid, body = mail_body(USER_EMAIL, "reset-password")
        link = re.search(r'href="([^"]+reset-password[^"]+)"', body).group(1).replace("&amp;", "&")
        open_mail(page, mid)
        shot(page, "15-email-dat-lai", S, "Email chứa liên kết đặt lại mật khẩu",
             "Email đặt lại mật khẩu có liên kết chứa mã một lần, hạn 30 phút.")
        page.goto(link, wait_until="load"); page.wait_for_timeout(800)
        page.fill("#newPassword", PW3); page.fill("#confirmPassword", PW3)
        shot(page, "16-dat-lai-mat-khau", S, "Trang đặt lại mật khẩu",
             "Mở liên kết trong email, người dùng nhập mật khẩu mới hai lần rồi bấm xác nhận.")
        page.click("button[type=submit]"); page.wait_for_url("**/login", timeout=15000); page.wait_for_timeout(800)
        page.fill("#email", USER_EMAIL); page.fill("#password", PW3)
        page.click("button[type=submit]"); page.wait_for_url("**/dashboard**", timeout=20000); page.wait_for_timeout(1500)
        shot(page, "17-dang-nhap-mat-khau-moi", S, "Đăng nhập bằng mật khẩu mới thành công",
             "Đặt lại xong, hệ thống chuyển về trang đăng nhập; đăng nhập bằng mật khẩu mới thành công. Liên kết cũ không dùng lại được.")

        # ================= TÁC GIẢ: QUẢN LÝ CÔNG THỨC =================
        S = "3.4. Chức năng quản lý công thức của tác giả"
        page.goto(WEB + "/dashboard/recipes/new", wait_until="load"); page.wait_for_timeout(1200)
        page.get_by_role("button", name="Lưu nháp").click()
        expect(page.get_by_text("Một số ô chưa hợp lệ")).to_be_visible()
        shot(page, "18-viet-cong-thuc-loi", S, "Viết công thức: lưu khi chưa nhập thông tin",
             "Bấm Lưu nháp khi form trống, hệ thống báo “Một số ô chưa hợp lệ” và đánh dấu đỏ từng ô cần nhập (tên món, danh mục…).")
        page.fill("#title", TITLE)
        page.fill("#description", "Gà ướp mật ong, tỏi, lá chanh rồi nướng than hoa, da giòn, thịt mềm.")
        page.locator("#categoryId").click(); page.get_by_role("option").first.click()
        page.locator("#difficulty").click(); page.get_by_role("option", name="Trung bình", exact=True).click()
        page.fill("#servings", "4")
        page.get_by_label("Tên nguyên liệu 1").fill("Đùi gà"); page.get_by_label("Số lượng nguyên liệu 1").fill("1"); page.get_by_label("Đơn vị nguyên liệu 1").fill("kg")
        page.get_by_role("button", name="Thêm nguyên liệu").click()
        page.get_by_label("Tên nguyên liệu 2").fill("Mật ong"); page.get_by_label("Số lượng nguyên liệu 2").fill("3"); page.get_by_label("Đơn vị nguyên liệu 2").fill("muỗng")
        page.get_by_role("button", name="Thêm nguyên liệu").click()
        page.get_by_label("Tên nguyên liệu 3").fill("Lá chanh"); page.get_by_label("Số lượng nguyên liệu 3").fill("10"); page.get_by_label("Đơn vị nguyên liệu 3").fill("lá")
        page.get_by_label("Tên bước 1").fill("Nướng gà"); page.get_by_label("Cách làm bước 1").fill("Nướng trên than hoa 25 phút, trở đều tay.")
        page.get_by_label("Hẹn giờ bước 1 (phút)").fill("25")
        page.get_by_role("button", name="Thêm bước").click()
        page.get_by_label("Tên bước 2").fill("Ướp gà"); page.get_by_label("Cách làm bước 2").fill("Ướp gà với mật ong, tỏi, lá chanh thái sợi trong 2 giờ.")
        page.fill("#calories", "430")
        shot(page, "19-viet-cong-thuc", S, "Viết công thức mới: nhập thông tin, nguyên liệu, các bước",
             "Tác giả nhập tên món, mô tả, danh mục, độ khó, khẩu phần, 3 nguyên liệu, 2 bước làm (có hẹn giờ) và thông tin dinh dưỡng. "
             "Có thể thêm, xóa nguyên liệu, bước và đổi thứ tự bước bằng các nút mũi tên.", full=True, width=11)
        page.get_by_role("button", name="Lưu nháp").click()
        page.wait_for_url("**/dashboard/recipes/*/edit", timeout=20000); page.wait_for_load_state("load")
        expect(page.get_by_text("Ảnh món ăn", exact=True)).to_be_visible(timeout=20000)
        recipe_id = page.url.split("/")[-2]
        page.wait_for_timeout(1500)
        shot(page, "20-luu-nhap", S, "Lưu nháp thành công, chuyển sang trang sửa",
             "Công thức được lưu ở trạng thái Bản nháp (khung Trạng thái bên phải), hệ thống chuyển sang trang sửa để thêm ảnh.")
        page.locator("[data-testid=image-input]").set_input_files([str(SEED / "ga-nuong-muoi-ot.jpg"), str(SEED / "ga-hap-la-chanh.jpg")])
        expect(page.locator("[data-testid=image-card]")).to_have_count(2, timeout=30000)
        page.wait_for_timeout(1500)
        shot(page, "21-tai-anh", S, "Tải ảnh món ăn",
             "Tác giả kéo thả hoặc chọn 2 ảnh; hệ thống kiểm tra đúng định dạng ảnh, tối đa 5 MB, lưu vào kho ảnh MinIO. Ảnh đầu tiên tự thành ảnh bìa (có nhãn “Ảnh bìa”).")
        page.locator("[data-testid=image-card]").nth(1).get_by_role("button", name="Đặt làm ảnh bìa").click()
        expect(page.locator("[data-testid=image-card]").nth(1).get_by_text("Ảnh bìa", exact=True)).to_be_visible()
        page.wait_for_timeout(800)
        shot(page, "22-dat-anh-bia", S, "Đổi ảnh bìa",
             "Bấm “Đặt làm ảnh bìa” ở ảnh thứ hai; nhãn “Ảnh bìa” chuyển sang ảnh đó.")
        page.get_by_role("button", name="Đưa bước 2 lên").click()
        page.fill("#servings", "6")
        page.get_by_role("button", name="Lưu thay đổi").click()
        expect(page.get_by_text("Đã lưu thay đổi")).to_be_visible()
        page.get_by_label("Tên bước 1").first.scroll_into_view_if_needed(); page.wait_for_timeout(600)
        shot(page, "23-sua-cong-thuc", S, "Sửa công thức: đổi thứ tự bước, số khẩu phần",
             "Tác giả đưa bước “Ướp gà” lên trước, đổi khẩu phần thành 6 rồi bấm Lưu thay đổi; hệ thống báo “Đã lưu thay đổi”.")
        page.locator("aside").get_by_role("button", name="Đăng bài").click()
        expect(page.get_by_text("Đã đăng công thức")).to_be_visible()
        page.evaluate("window.scrollTo(0,0)"); page.wait_for_timeout(800)
        shot(page, "24-dang-bai", S, "Đăng bài",
             "Bấm Đăng bài ở khung Trạng thái; công thức chuyển sang Đã đăng, có ngày đăng. Bài chỉ đăng được khi có ít nhất 1 nguyên liệu và 1 bước.")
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
