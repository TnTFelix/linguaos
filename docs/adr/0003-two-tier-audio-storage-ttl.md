# ADR 0003: Lưu trữ âm thanh 2 tầng (Ephemeral TTL 15p & Archival TTL 30–90 ngày) + Lua Quota

- **Trạng thái:** Đã chấp thuận (2026-11-29)
- **Tham chiếu:** Blueprint v2.2 §3.2c, §3.2f, §9.5

## Bối cảnh
1. Nguyên tắc tối thiểu hóa dữ liệu yêu cầu mặc định không lưu âm thanh thô lâu dài, nhưng Luồng B (chấm phát âm Azure qua hàng đợi ARQ) cần đọc đoạn âm thanh mà không được đẩy mảng byte lớn vào Redis.
2. Bộ đếm hạn mức thoại cần kiểm soát đồng thời hạn mức con của hồ sơ, hạn mức ngày của cả gia đình và số dư ví Top-up mà không làm tăng nhầm bộ đếm khi bị từ chối.

## Quyết định
1. **Tách 2 bucket lưu trữ đối tượng:**
   - `ephemeral-audio` (thuộc đồng ý `voice_processing`): lưu tạm đoạn âm thanh mã hóa, worker Luồng B xóa ngay trong khối `finally`, kèm Lifecycle Rule quét xóa cứng sau 15 phút.
   - `exam-audio` (thuộc đồng ý riêng `audio_retention`): chỉ lưu các bài kiểm tra định kỳ với hạn `audio_retain_until` (30–90 ngày).
2. **Redis Lua Script kiểm tra trước khi trừ:** Thực hiện `GET` kiểm tra tổng khả dụng (`min(profile_rem, account_rem) + topup_rem >= consumed`) trước khi gọi `INCRBY`/`DECRBY`, đảm bảo tính nguyên tử tuyệt đối.
