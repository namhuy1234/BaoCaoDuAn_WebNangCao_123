"""Kiểm thử phần hạ tầng bổ sung: MinIO (FR-FILE), Hangfire (FR-JOB-001..003), Redis (NFR-PERF-003),
OpenTelemetry + Jaeger + /metrics (FR-OBS-003).

Cần chạy: docker compose up -d --wait (PostgreSQL, MinIO, Redis, Jaeger, MailHog) và API ở cổng 5000.
Chạy: python scripts/test_hatang.py
"""
import io
import json
import secrets
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zlib

sys.stdout.reconfigure(encoding="utf-8")
BASE = "http://localhost:5000"
API = BASE + "/api/v1"
results = []


def check(name, ok, info=""):
    results.append(bool(ok))
    print(("DAT " if ok else "LOI ") + name + (f"  ({info})" if info != "" else ""))


def call(method, path, body=None, token=None, raw=None, ctype="application/json", url=None):
    req = urllib.request.Request(url or API + path, method=method,
                                 data=raw if raw is not None else (json.dumps(body).encode() if body is not None else None))
    req.add_header("Content-Type", ctype)
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
            return r.status, (json.loads(data) if data and "json" in r.headers.get("Content-Type", "") else data)
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def png(w, h):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    rows = b"".join(b"\x00" + bytes((x * 3 % 256, y % 256, 120)) * 1 for y in range(h) for x in [0]) if False else \
        b"".join(b"\x00" + b"".join(bytes(((x * 7) % 256, (y * 5) % 256, 90)) for x in range(w)) for y in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def redis(*args):
    return subprocess.run(["docker", "exec", "culinary-redis", "redis-cli", *args], capture_output=True, text=True).stdout.strip()


def size_of(url):
    from PIL import Image
    with urllib.request.urlopen(url, timeout=30) as r:
        return Image.open(io.BytesIO(r.read())).size


# ---------------------------------------------------------------- tài khoản thử
email = f"hatang-{secrets.token_hex(4)}@culinaryblog.local"
s, auth = call("POST", "/auth/register", {"email": email, "password": "Thu@Hatang123", "displayName": "Kiểm thử hạ tầng"})
token = auth["accessToken"]
check("Đăng ký tài khoản thử", s == 201, s)

# ---- FR-JOB-001: email chào mừng gửi qua Hangfire tới MailHog
found = False
for _ in range(20):
    s, box = call("GET", "", url=f"http://localhost:8025/api/v2/search?kind=to&query={email}")
    if s == 200 and box["total"] >= 1:
        found = True
        break
    time.sleep(1)
check("FR-JOB-001: email chào mừng do job Hangfire gửi tới MailHog", found)

# ---------------------------------------------------------------- FR-FILE: MinIO
s, cats = call("GET", "/categories")
cat_id = cats[0]["id"]
s, r = call("POST", "/recipes", {"title": "Món thử hạ tầng " + secrets.token_hex(3), "description": "Thử MinIO và Hangfire",
                                 "categoryId": cat_id, "prepTime": 10, "cookTime": 10, "servings": 2, "difficulty": "Easy",
                                 "ingredients": [{"name": "Gạo", "quantity": 1, "unit": "kg"}],
                                 "steps": [{"title": "Nấu", "description": "Nấu chín"}]}, token)
rid = r["id"]
boundary = "----hatang" + secrets.token_hex(6)
body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.png\"\r\nContent-Type: image/png\r\n\r\n").encode() \
    + png(1200, 900) + f"\r\n--{boundary}--\r\n".encode()
s, img = call("POST", f"/recipes/{rid}/images", raw=body, token=token, ctype=f"multipart/form-data; boundary={boundary}")
check("Tải ảnh 1200x900 lên", s == 201, s)
check("FR-FILE-001: ảnh lưu trên MinIO (địa chỉ bucket culinary)", img["originalUrl"].startswith("http://localhost:9000/culinary/recipes/"), img["originalUrl"])
s, _ = call("GET", "", url=img["originalUrl"])
check("Ảnh trên MinIO đọc công khai được (bucket policy)", s == 200, s)

# ---- FR-JOB-002: job Hangfire tạo ảnh vừa và ảnh thu nhỏ
variants = None
for _ in range(30):
    s, detail = call("GET", f"/recipes/manage/{rid}", token=token)
    image = detail["images"][0]
    if image.get("thumbnailUrl"):
        variants = image
        break
    time.sleep(1)
check("FR-JOB-002: job nền tạo ảnh vừa và ảnh thu nhỏ", variants is not None)
if variants:
    check("Ảnh thu nhỏ đúng 300x300", size_of(variants["thumbnailUrl"]) == (300, 300), size_of(variants["thumbnailUrl"]))
    mw, mh = size_of(variants["mediumUrl"])
    check("Ảnh vừa nằm trong khung 800x600, giữ tỉ lệ 4:3", mw <= 800 and mh <= 600 and abs(mw / mh - 4 / 3) < 0.02, (mw, mh))

# ---- FR-FILE-002: xóa ảnh xóa cả 3 file trên MinIO
s, _ = call("DELETE", f"/recipes/{rid}/images/{img['id']}", token=token)
time.sleep(1)
gone = [call("GET", "", url=u)[0] for u in (img["originalUrl"], variants["mediumUrl"], variants["thumbnailUrl"])] if variants else []
check("FR-FILE-002: xóa ảnh xóa cả ảnh gốc, ảnh vừa, ảnh thu nhỏ trên MinIO", s == 204 and gone and all(c == 404 for c in gone), (s, gone))

# ---------------------------------------------------------------- NFR-PERF-003: Redis
call("GET", "/categories")
check("NFR-PERF-003: danh sách danh mục được cache trong Redis", redis("exists", "culinary:categories:all") == "1")
ttl = int(redis("ttl", "culinary:categories:all") or 0)
check("Cache danh mục có hạn 30 phút", 1700 < ttl <= 1800, ttl)
s, _ = call("PATCH", f"/recipes/{rid}/publish", token=token)
check("Đăng bài làm cache danh mục bị xóa ngay (số bài thay đổi)", s == 200 and redis("exists", "culinary:categories:all") == "0", s)
s, cats2 = call("GET", "/categories")
before = next(c["recipeCount"] for c in cats if c["id"] == cat_id)
after = next(c["recipeCount"] for c in cats2 if c["id"] == cat_id)
check("Đọc lại danh mục thấy số bài mới (không dùng dữ liệu cũ)", after == before + 1, (before, after))

# ---------------------------------------------------------------- FR-JOB-003: sitemap
s, xml = call("GET", "", url=BASE + "/sitemap.xml")
check("FR-JOB-003: /sitemap.xml do job tạo, đúng chuẩn sitemaps.org", s == 200 and b"sitemaps.org/schemas/sitemap/0.9" in xml and b"/recipes/" in xml, s)
s, page = call("GET", "", url=BASE + "/hangfire/recurring")
check("Job sitemap được lên lịch định kỳ (cron 0 2 * * *)", s == 200 and b"sitemap-generation" in page, s)

# ---------------------------------------------------------------- FR-OBS-003: OpenTelemetry
s, metrics = call("GET", "", url=BASE + "/metrics")
text = metrics.decode() if isinstance(metrics, bytes) else ""
check("FR-OBS-003: /metrics có chỉ số HTTP của ASP.NET Core", s == 200 and "http_server_request_duration_seconds" in text, s)
check("Có chỉ số nghiệp vụ tự định nghĩa (ảnh tải lên, bài đăng)", "culinary_images_uploaded" in text and "culinary_recipes_published" in text)
time.sleep(6)  # trace gửi theo lô
s, traces = call("GET", "", url="http://localhost:16686/api/traces?service=CulinaryBlog.API&limit=20&lookback=15m")
ops = {sp["operationName"] for t in (traces.get("data") or []) for sp in t["spans"]} if s == 200 else set()
check("Jaeger nhận trace của API", s == 200 and len(traces.get("data") or []) > 0, len(traces.get("data") or []) if s == 200 else s)
check("Trace có cả span câu lệnh SQL tới PostgreSQL", any("culinaryblog" in o or "SELECT" in o or "postgres" in o.lower() for o in ops), sorted(ops)[:5])

call("DELETE", f"/recipes/{rid}", token=token)
print(f"\nTong: {sum(results)}/{len(results)} dat")
sys.exit(0 if all(results) else 1)
