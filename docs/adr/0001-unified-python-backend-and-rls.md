# ADR 0001: Thống nhất Backend Python, ARQ Queue & PostgreSQL FORCE RLS O(1)

- **Trạng thái:** Đã chấp thuận (2026-11-29)
- **Tham chiếu:** Blueprint v2.2 §3.3, §3.4

## Bối cảnh
Bản nháp đầu tiên (v1) pha trộn Python (LiveKit Agents) với Node.js (`BullMQ`, `ts-fsrs` chạy phía client) và chỉ bật RLS cơ bản trên một bảng mà không xử lý trường hợp biến phiên PostgreSQL rỗng (`''::uuid`), đồng thời yêu cầu `JOIN` bảng cha khi kiểm tra quyền ở các bảng con có tần suất đọc/ghi cao như `fsrs_cards`.

## Quyết định
1. **Một ngôn ngữ Backend duy nhất (Python 3.12+):** Sử dụng `FastAPI` + `SQLAlchemy 2.0 (asyncpg)` + `Alembic` + hàng đợi bất đồng bộ `ARQ` trên Redis + `py-fsrs` tính lịch ôn tập hoàn toàn phía server.
2. **Tách vai trò kết nối PostgreSQL:** Migration chạy bằng `lingua_admin`, trong khi ứng dụng chạy bằng role `lingua_app` (`NOSUPERUSER`, `NOBYPASSRLS`) kết hợp `ENABLE ROW LEVEL SECURITY` và `FORCE ROW LEVEL SECURITY` trên toàn bộ 18 bảng đa thuê bao.
3. **Hàm ngữ cảnh an toàn & Khóa ngoại kép O(1):**
   - Dùng `NULLIF(current_setting('app.account_id', true), '')::uuid` để tránh lỗi ép kiểu chuỗi rỗng trên connection pool.
   - Denormalize cột `account_id` kèm khóa ngoại kép `(learner_profile_id, account_id) REFERENCES learner_profiles(id, account_id)` xuống các bảng con để chính sách RLS kiểm tra trực tiếp `account_id = app_current_account_id()` với độ phức tạp `O(1)`.
