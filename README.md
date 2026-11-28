# Culinary Blog – Nền tảng chia sẻ công thức nấu ăn

Đồ án môn **Phát triển ứng dụng Web nâng cao** (CTK47-PM, Trường Đại học Đà Lạt) – bài cá nhân.

| | |
|---|---|
| Sinh viên | Đặng Nam Huy – MSSV 2312632 |
| Giảng viên | Nguyễn Văn Phúc |
| Mã nguồn | https://github.com/namhuy1234/BaoCaoDuAn_WebNangCao_123 (nhánh `main`) |
| Mã nguồn từng lab | https://github.com/namhuy1234/DNH_Web-n-ng-cao_CTK47-PM (nhánh `huy-lab2` … `huy-lab8`) |
| Đặc tả | SRS Culinary Blog v1.0.0 |

Backend **.NET 10 Minimal API** theo Clean Architecture + CQRS (MediatR), **PostgreSQL 16**, **MinIO**, **Redis**, **Hangfire**, **OpenTelemetry**;
frontend **Next.js 16** (App Router, React 19, TypeScript, Tailwind CSS 4, shadcn/ui).
Dữ liệu mẫu gồm 24 danh mục, 120 công thức, **mỗi món đều có ảnh** (ảnh tự do bản quyền từ Wikimedia Commons).

---

## Bảng theo dõi tiến độ theo SRS v1.0.0

Trạng thái ghi đúng theo mã nguồn hiện tại: **Hoàn thành**, **Một phần** (làm khác SRS hoặc thiếu một phần), **Chưa làm**.

| Nhóm yêu cầu | Nội dung | Backend | Frontend | Trạng thái |
|---|---|---|---|---|
| FR-AUTH-001, 002 | Đăng ký, đăng nhập (khóa 15 phút khi sai 5 lần), email chào mừng | `/auth/register`, `/auth/login` | `/register`, `/login` | Hoàn thành |
| FR-AUTH-003 | Đăng nhập Google OAuth 2.0 | `/auth/google` kiểm tra ID token | Nút “Tiếp tục với Google” (hiện khi điền `NEXT_PUBLIC_GOOGLE_CLIENT_ID`) | Hoàn thành |
| FR-AUTH-004, 005 | Làm mới token (xoay vòng refresh token), đăng xuất thu hồi token | `/auth/refresh`, `/auth/logout` | Tự refresh khi 401 | Hoàn thành |
| FR-AUTH-006, 007 | Xem, cập nhật hồ sơ, ảnh đại diện | `/auth/me`, `/auth/me/avatar` | `/dashboard/profile` | Hoàn thành |
| Bổ sung | Đổi mật khẩu, quên/đặt lại mật khẩu qua email | `/auth/change-password`, `/auth/forgot-password`, `/auth/reset-password` | `/dashboard/password`, `/forgot-password`, `/reset-password` | Hoàn thành |
| FR-CAT-001, 002 | Danh sách danh mục, chi tiết danh mục kèm công thức | `GET /categories`, `GET /categories/{slug}` | `/categories`, `/categories/[slug]` | Hoàn thành |
| FR-CAT-003 → 005 | Tạo, sửa, xóa danh mục (Admin) | `POST/PUT/DELETE /categories` | `/dashboard/categories` | Hoàn thành |
| FR-RCP-001, 002 | Danh sách có phân trang, lọc, sắp xếp; chi tiết công thức | `GET /recipes`, `GET /recipes/{slug}` | `/recipes`, `/recipes/[slug]` | Hoàn thành |
| FR-RCP-003, 004 | Tạo, sửa công thức (rowVersion chống ghi đè) | `POST/PUT /recipes` | `/dashboard/recipes/new`, `/edit` | Hoàn thành |
| FR-RCP-005, 006 | Đăng / gỡ đăng / lưu trữ | `PATCH /recipes/{id}/publish`, `unpublish`, `archive` | Khung trạng thái ở trang sửa | Hoàn thành |
| FR-RCP-007 | Xóa công thức | Xóa mềm + khôi phục (theo NFR-REL-003) | Tab Đã xóa, nút Khôi phục | Hoàn thành (xóa mềm) |
| FR-RCP-008 | Upload ảnh, ảnh chính, xóa ảnh | Kiểm tra MIME + magic bytes, tối đa 5 MB | Kéo thả, tiến độ, ảnh bìa | Hoàn thành |
| FR-RCP-009, 010 | Thêm/sửa/xóa nguyên liệu và bước, sắp lại thứ tự bước | `/recipes/{id}/ingredients`, `/steps` | Form động trong trang sửa | Hoàn thành |
| FR-SRCH-001 → 004 | Tìm kiếm toàn văn (tsvector), lọc, sắp xếp, phân trang | `GET /recipes/search` | `/recipes/search` | Hoàn thành |
| FR-FILE-001, 002 | Lưu và xóa file trên MinIO | `MinioFileStorageService`, bucket đọc công khai, xóa cả ảnh thu nhỏ | Ảnh hiển thị từ http://localhost:9000 | Hoàn thành |
| FR-JOB-001 → 003 | Tác vụ nền Hangfire: email (thử lại 3 lần), thu nhỏ ảnh 300x300 + 800x600, sitemap 02:00 UTC | Hangfire + PostgreSQL, trang `/hangfire` | Thẻ dùng ảnh 800x600 | Hoàn thành |
| FR-OBS-001, 002 | Health check, log có cấu trúc (Serilog, CorrelationId) | `/health`, `/health/live`, `/health/ready`, log JSON theo ngày | `/dashboard/logs` | Hoàn thành |
| FR-OBS-003 | OpenTelemetry tracing và metrics | Trace (HTTP, SQL) gửi Jaeger, chỉ số ở `/metrics` | – | Hoàn thành |
| NFR-SEC | Băm mật khẩu Identity, JWT 15 phút, rate limit, CORS, header bảo mật, phân quyền theo chủ bài | Có | Token trong bộ nhớ | Hoàn thành |
| NFR-PERF-001, 002 | p95 ≤ 500 ms, ≥ 100 người dùng đồng thời | Đo 100 luồng song song: 0 lỗi, p95 169–434 ms (`docs/ket-qua-tai-100-nguoi.txt`) | – | Hoàn thành |
| NFR-PERF-003 | Redis cache | Danh mục 30 phút; danh sách, tìm kiếm, chi tiết 5 phút; tự xóa khi dữ liệu đổi | – | Hoàn thành |
| NFR-SEO | Metadata, Open Graph, JSON-LD `Recipe`, `sitemap.xml`, `robots.txt`, slug thân thiện | – | Có | Hoàn thành |

---

## Kết quả kiểm thử

| Bộ kiểm thử | Lệnh | Kết quả |
|---|---|---|
| Unit test backend (xUnit) | `dotnet test CulinaryBlog.slnx` | xem `docs/ket-qua-unit-test.txt` |
| Unit test frontend (node:test) | `cd frontend; npm run test:utils` | xem `docs/ket-qua-test-utils.txt` |
| Kiểm tra kiểu, lint | `cd frontend; npm run typecheck; npm run lint` | 0 lỗi |
| API (Python) | `python scripts/test_lab8_api.py` | xem `docs/ket-qua-api-lab8.txt` |
| Giao diện (Playwright) | `python scripts/test_lab8_ui.py` | xem `docs/ket-qua-giao-dien-lab8.txt` |
| Bảo mật | `python scripts/test_security.py` | xem `docs/ket-qua-bao-mat.txt` |
| Hạ tầng (MinIO, Hangfire, Redis, OpenTelemetry) | `python scripts/test_hatang.py` | 19/19 đạt |
| Đo tải 100 người dùng | `node tools/load-test.mjs --requests 3000 --concurrency 100` | `docs/ket-qua-tai-100-nguoi.txt` |
| Chạy thử như máy mới | `bash scripts/smoke-test.sh` | CI job `smoke` trên GitHub Actions |

CI (`.github/workflows/ci.yml`) chạy ở mỗi lần đẩy code: build + test backend, kiểm tra kiểu + lint + test + build frontend,
kiểm tra cú pháp các công cụ, và job **smoke** dựng toàn bộ hệ thống trên máy Ubuntu sạch rồi gọi thử các địa chỉ chính.

---

## Tài khoản demo và địa chỉ

| Vai trò | Email | Mật khẩu |
|---|---|---|
| Quản trị viên | `admin@culinaryblog.local` | `Dev@Culinary123` |
| Tác giả | `author1@culinaryblog.local` … `author5@culinaryblog.local` | `Dev@Culinary123` |

Mật khẩu mẫu là `Seed:Password` trong `src/CulinaryBlog.API/appsettings.Development.json`, chỉ dùng trên máy phát triển.

| Dịch vụ | Địa chỉ |
|---|---|
| Trang web | http://localhost:3000 |
| Trang quản lý | http://localhost:3000/dashboard |
| API | http://localhost:5000/api/v1 |
| Tài liệu API (Scalar) | http://localhost:5000/scalar/v1 |
| Health check | http://localhost:5000/health |
| MailHog (email thử nghiệm) | http://localhost:8025 |
| MinIO (kho ảnh, đăng nhập `culinary` / `culinary_dev_only`) | http://localhost:9001 |
| Hangfire (tác vụ nền) | http://localhost:5000/hangfire |
| Jaeger (trace OpenTelemetry) | http://localhost:16686 |
| Chỉ số Prometheus | http://localhost:5000/metrics |
| Sitemap | http://localhost:3000/sitemap.xml |

---

## Cài đặt và chạy

Cần: **Docker Desktop**, **.NET SDK 10**, **Node.js 20.9+** (nên dùng LTS), Git. Không cần cài PostgreSQL.

```powershell
git clone https://github.com/namhuy1234/BaoCaoDuAn_WebNangCao_123.git
```
```powershell
cd BaoCaoDuAn_WebNangCao_123
```
```powershell
.\run-dev.bat
```

Mở Docker Desktop trước. Script kiểm tra phần mềm và cổng, bật PostgreSQL + MailHog bằng Docker, chạy backend và frontend
trong hai cửa sổ riêng rồi mở trình duyệt. Lần đầu backend tự tạo database, dữ liệu mẫu và gắn ảnh cho từng món
(mất 1–3 phút, frontend cài thư viện thêm vài phút).

- `.\run-dev.bat prod`: build rồi chạy bản chính thức của frontend.
- `.\run-dev.bat check`: chỉ kiểm tra máy đã đủ điều kiện chưa.
- macOS / Linux: `bash run-dev.sh` (thêm `check` để kiểm tra).
- Máy đã cài PostgreSQL ở cổng 5432: `$env:POSTGRES_PORT=5433` rồi chạy lại.

Chạy từng bước (không dùng script):

```powershell
docker compose up -d --wait
```
```powershell
dotnet run --project src/CulinaryBlog.API
```
```powershell
cd frontend; Copy-Item .env.example .env.local; npm ci; npm run dev
```

Xóa sạch dữ liệu để tạo lại từ đầu: `docker compose down -v`.

---

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `src/CulinaryBlog.Domain` | Entity, enum, quy tắc nghiệp vụ (không phụ thuộc thư viện ngoài) |
| `src/CulinaryBlog.Application` | Command/Query (MediatR), validator (FluentValidation), DTO, interface |
| `src/CulinaryBlog.Infrastructure` | EF Core + PostgreSQL, Identity, JWT, email, lưu file, đọc log, dữ liệu mẫu và ảnh mẫu |
| `src/CulinaryBlog.API` | Minimal API endpoint, xác thực, rate limit, CORS, tài liệu API, Serilog |
| `tests/CulinaryBlog.UnitTests` | Unit test xUnit, kiểm tra kiến trúc |
| `frontend` | Next.js: trang công khai, đăng nhập, trang quản lý |
| `scripts`, `tools` | Kiểm thử API/giao diện (Python), smoke test (Bash), đo tải (JavaScript), phân tích log (Python), báo cáo SQL |
| `docs` | Kết quả kiểm thử, ảnh minh chứng, lịch sử các lab (`docs/LICH_SU_CAC_LAB.md`) |

## Nguồn ảnh

Ảnh món ăn lấy từ **Wikimedia Commons** với giấy phép tự do (CC0, Public domain, CC BY, CC BY-SA).
Tác giả, giấy phép và liên kết gốc của từng ảnh ghi trong
`src/CulinaryBlog.Infrastructure/Persistence/Seed/Images/NGUON_ANH.md`.
