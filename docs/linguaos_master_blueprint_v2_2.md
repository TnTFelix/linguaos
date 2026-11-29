# LinguaOS — Master Blueprint v2.2 (Bản khóa kiến trúc trước Sprint 1)

> **Phạm vi:** Loa AI để bàn (OEM ESP32-S3) + Web App/PWA đa hồ sơ, từ học sinh lớp 3 đến người lớn đạt IELTS 8.0, tại Việt Nam.
> **Ngày khóa bản v2.2:** 29/11/2026. Nhật ký thay đổi từ v1 → v2.1 nằm ở **Phụ lục A**; các nâng cấp & bản vá kỹ thuật từ v2.1 → v2.2 nằm ở **Phụ lục B**; gói triển khai nằm ở **§9 Build Pack**.

> [!IMPORTANT]
> Mọi con số chi phí trong tài liệu này là **ước tính minh họa kèm giả định rõ ràng** và phải được thay bằng số đo thực tế từ đợt Pilot (Tuần 5–8) trước khi đặt hàng phần cứng MOQ ở cổng Go/No-Go (Tuần 10). Mục pháp lý (§6) là danh mục kỹ thuật tham chiếu để làm việc với luật sư, **không thay thế tư vấn pháp lý chính thức**.

---

## 0. Tóm tắt điều hành

Bản v2.2 giữ nguyên định vị cốt lõi đã kiểm chứng của v1/v2.1 (1 loa dùng chung gia đình tối đa 3 hồ sơ, bán hạn mức phút thoại có kiểm soát, khung sư phạm Four Strands + FSRS, tách luồng hội thoại thời gian thực và luồng chấm điểm bất đồng bộ), đồng thời **khóa chặt toàn bộ 6 rủi ro chiến lược từ v1 và 8 lỗ hổng kỹ thuật/vận hành phát hiện ở v2.1** trước khi viết dòng code đầu tiên:

| # | Nhóm vấn đề đã khóa ở v2.2 | Quyết định chốt | Tham chiếu |
|---|---|---|---|
| 1 | **Pháp lý Việt Nam 2026** | Áp dụng Luật BVDLCN `91/2025/QH15` + NĐ `356/2025`, Luật AI `134/2025/QH15` + QĐ `33/2026`; đồng ý kép cho mọi hồ sơ `< 16` tuổi (tính bảo thủ đến hết tháng sinh thứ 16) | §3.4, §6, §9.5 |
| 2 | **Biên gộp thuê bao & Chi phí ẩn** | Định giá lại IELTS Sprint (`549k/25p`); bật **nén ngữ cảnh (Context Compression)** để phí Realtime không phình bậc hai ở phiên dài; tách **chi phí Coach** sang mô hình **BYOC + Mua lẻ phiếu chấm** | §1.3, §1.4, §1.7, §3.2 |
| 3 | **Nhận diện & chống dùng ké trên loa** | Không dùng vân giọng sinh trắc học; xoay vòng 1 nút bấm kèm **khóa cứng độ khó/chủ đề theo hồ sơ** + tùy chọn `require_app_unlock` cho hồ sơ Người lớn | §3.2a, §9.5 |
| 4 | **Rủi ro phần cứng ESP32-S3** | Đua song song từ Tuần 1: **WebSocket+Opus qua Cloud Gateway** đấu với **LiveKit ESP32 WebRTC SDK**; kiểm soát sát sao **Internal SRAM (`≥ 45KB`)** bên cạnh PSRAM | §3.1, §7 |
| 5 | **Lỗ hổng lưu trữ âm thanh Luồng B** | Tách bạch **Bộ đệm xử lý tạm (`TTL 15 phút`, xóa ngay sau chấm)** với **Lưu trữ bài thi định kỳ (`TTL 30–90 ngày`, cần consent riêng)**; không đẩy raw audio vào Redis | §3.2f, §3.4 |
| 6 | **Lỗi Schema RLS, Quota Lua & Onboarding** | Sửa lỗi ép kiểu `NULLIF` + composite FK giúp RLS chạy `O(1)`; sửa Lua script Redis **kiểm tra trước khi cộng** + rơi sang ví Top-up; bổ sung **Placement Test thích ứng 10–15 phút** ngay ở Sprint 1 | §2.6, §3.4, §9.3, §9.5 |

---

## 1. Mô hình thương mại & kinh tế đơn vị

### 1.1 Định vị sản phẩm
- **1 loa dùng chung gia đình**, tối đa 3 hồ sơ: **Tiểu học (L3–5)**, **Thiếu niên (L6–11)**, **Người lớn / IELTS**.
- **Không bán thoại AI không giới hạn.** Khi hết phút thoại trong ngày, học viên vẫn học Đọc, Viết, Nghe và ôn thẻ từ vựng FSRS không giới hạn trên Web App/PWA (hoặc dùng thêm phút từ ví Top-up còn hạn).
- Phần cứng là kênh thu hút và tạo thói quen hàng ngày tại bàn học; **lợi nhuận dài hạn nằm ở thuê bao phần mềm và gói dịch vụ cộng thêm**.

### 1.2 Kinh tế đơn vị phần cứng

| Khoản mục | v1 | v2.2 (ước tính thận trọng) |
|---|---|---|
| Giá bán niêm yết | 1.690.000đ | 1.690.000đ |
| Thuế GTGT (nếu giá niêm yết đã gồm VAT 8–10%; kế toán xác nhận) | không tính | −154.000đ |
| Giá vốn hàng bán — COGS (OEM + đo kiểm hợp quy phân bổ + hộp + vận chuyển) | −800.000đ | −800.000đ |
| Phí cổng thanh toán / COD / hoàn đơn (~3%) | không tính | −50.000đ |
| Dự phòng bảo hành & đổi mới 12 tháng (~7%) | không tính | −118.000đ |
| **Biên lợi nhuận gộp thực trên mỗi thiết bị** | ~890.000đ | **~568.000đ** |

- Với chi phí thu hút khách hàng (CAC) dự kiến `450.000đ – 650.000đ`, phần cứng giúp **thu hồi vốn quảng cáo ngay ngày đầu**, tránh âm dòng tiền khi tăng trưởng.
- Nhu cầu vốn lưu động cho lô MOQ đầu tiên (300–500 máy): **240–400 triệu đồng tiền hàng** + chi phí đo kiểm hợp quy vô tuyến/EMC + ngân sách ra mắt.

### 1.3 Biên gộp thuê bao theo mức sử dụng & Ràng buộc kỹ thuật chống đội giá

**Giả định tính toán:** `1 USD ≈ 26.000đ`; luồng hội thoại Realtime trung bình `~0,012 USD/phút` (`≈ 312đ/phút` **với điều kiện bắt buộc bật nén cửa sổ ngữ cảnh ở §3.2b**; nếu không nén ngữ cảnh, phút thứ 15–20 có thể đắt gấp 3–5 lần phút đầu); chấm phát âm bất đồng bộ Azure `≈ 30–70đ/phút thoại`; chi phí cố định/tháng (cổng thanh toán, hạ tầng DB/Redis, LLM chấm bài viết, Zalo ZNS/Email): `25k` (Cá nhân), `40k` (Gia đình), `35k` (IELTS Sprint). Chưa trừ VAT đầu ra (nếu chịu VAT, biên gộp giảm thêm ~4–6 điểm %).

| Gói cước | Giá / tháng | Quota tối đa / tháng | Margin @40% dùng | @60% dùng | @80% dùng | @100% dùng |
|---|---|---|---|---|---|---|
| Cá nhân | 299.000đ | 600 phút (20p/ngày) | 64% | 50% | 37% | 23% |
| Gia đình (≤3 hồ sơ) | 449.000đ | 1.050 phút (35p/ngày) | 59% | 43% | 27% | 11% |
| *IELTS Sprint (cũ - v1)* | *399.000đ* | *900 phút (30p/ngày)* | *57%* | *40%* | *23%* | ***5,5% (Loại bỏ)*** |
| **IELTS Sprint (chuẩn v2.2)** | **549.000đ** | **750 phút (25p/ngày)** | **71%** | **61%** | **52%** | **42%** |

### 1.4 Bảng giá & chính sách hạn mức chính thức

| Sản phẩm / Gói | Giá đề xuất | Quyền lợi cốt lõi | Cơ chế bảo vệ biên lợi nhuận |
|---|---|---|---|
| **Cá nhân** (1 hồ sơ) | 299.000đ / tháng | 20 phút thoại/ngày; 1 đề thi thử/tháng; AI chấm | Giới hạn phiên tối đa 20 phút |
| **Gia đình** (≤ 3 hồ sơ) | 449.000đ / tháng | Tổng 35 phút/ngày; **chia hạn mức con mặc định**: Bé 15p, Thiếu niên 15p, Người lớn 20p (tổng dùng thực tế cả nhà không vượt 35p/ngày) | Ngăn 1 thành viên tiêu cạn phút của cả nhà |
| **IELTS Sprint** (1 hồ sơ) | 549.000đ / tháng | 25 phút thoại/ngày; Examiner Mode; phân tích phát âm chuyên sâu; 4 đề thi thử AI/tháng | Đảm bảo margin ≥ 42% ngay cả khi dùng 100% hạn mức |
| **Gói Quý / Năm** | Giảm 10% / 15% | Như gói tháng tương ứng | Giải quyết bài toán thẻ nội địa/QR không tự trừ tiền định kỳ, giảm churn |
| **Ví Top-up phút thoại** | 49.000đ / 60 phút | Cộng dồn, **hết hạn sau 60 ngày**; chỉ trừ khi đã dùng hết hạn mức ngày của gói chính | Margin ~55%; giải tỏa nhu cầu ôn gấp trước ngày thi mà không phá cấu trúc gói |

**Chính sách dùng thử (Trial):** **7 ngày × 10 phút/ngày** (chi phí cloud tối đa ~25.000đ/người dùng thử), bắt buộc xác thực số điện thoại hoặc danh tính thiết bị phần cứng để chống tạo tài khoản ảo hàng loạt. Màn hình đăng ký hiển thị minh bạch ngày kết thúc dùng thử và cơ chế gia hạn.

### 1.5 Cổng thanh toán & Thuế
- Hỗ trợ chuyển khoản VietQR động (**PayOS / SePay** — triển khai trước ở Sprint 1 vì tốc độ đối soát nhanh và phí thấp), mở rộng sang VNPay / MoMo / ZaloPay ở Sprint 2–3.
- Mọi webhook thanh toán bắt buộc có `idempotency_key` độc nhất ở tầng DB và xuất hóa đơn điện tử theo quy định thuế.
- Duy trì kiến trúc **PWA trên Web** để tránh phí hoa hồng 15–30% của kho ứng dụng đối với các giao dịch mua gói thuê bao số.

### 1.6 Cổng quyết định trước khi đặt MOQ phần cứng (Go/No-Go Tuần 10)
Chỉ ký đặt sản xuất lô 300–500 máy khi dữ liệu thực tế từ đợt Pilot (Tuần 5–8) thỏa mãn **đồng thời 4 điều kiện**:
1. Biên lợi nhuận gộp thuê bao đo theo hóa đơn cloud thực tế **≥ 45%** ở phân vị P75 người dùng hoạt động.
2. Tỷ lệ hoàn thành nhiệm vụ nói **≥ 70%**, tỷ lệ giữ chân tuần thứ 4 (W4 Retention) **≥ 40%**.
3. Firmware PoC trên bo mạch mẫu vượt qua toàn bộ ngưỡng kỹ thuật ở **§3.1** (đặc biệt là Internal SRAM và tỷ lệ đánh thức nhầm).
4. Luật sư và đơn vị đo kiểm xác nhận thông suốt hồ sơ nhập khẩu, hợp quy CR và DPIA (**§6**).

### 1.7 Mô hình vận hành & hạch toán chi phí Coach (BYOC + Phiếu chấm lẻ)
Để tránh chi phí nhân sự giáo viên ăn mòn biên lợi nhuận thuê bao (vốn chỉ dự phòng 25k–40k chi phí vận hành cố định/tháng):
1. **Trong gói thuê bao cơ bản (`299k / 449k / 549k`):** Toàn bộ lượt chấm Writing/Speaking hàng tháng là **AI chấm hiệu chuẩn**. Việc lấy mẫu ngẫu nhiên 5% bài để chuyên gia đối chiếu (§5.1) là hoạt động kiểm định chất lượng nội bộ (QA/R&D), không cam kết SLA trả bài cá nhân bởi giáo viên.
2. **Mô hình BYOC (Bring Your Own Coach — Miễn phí nền tảng):** Phụ huynh hoặc học viên IELTS có thể mời gia sư riêng / giáo viên trung tâm của mình vào hồ sơ (`coach_type = 'external_byoc'`). Giáo viên nhận quyền theo dõi tiến độ, nghe lại bài thi định kỳ (nếu có consent), chấm điểm và giao bài tập khắc phục. LinguaOS không tốn chi phí lương giáo viên nhưng tăng mạnh độ gắn kết (lock-in).
3. **Gói Phiếu chấm Coach LinguaOS (Coach Credit Pack — Bán lẻ cộng thêm):** Học viên không có gia sư riêng có thể mua gói phiếu chấm bởi đội ngũ giám khảo cộng tác viên đã xác minh của LinguaOS (`coach_type = 'lingua_staff'`), ví dụ **199.000đ / 2 phiếu** hoặc **449.000đ / 5 phiếu** (hạn dùng 90 ngày, biên lợi nhuận gộp mục tiêu 45–50% sau khi trả thù lao chấm bài). Mỗi phiếu dùng cho 1 bài Writing đầy đủ hoặc 1 bài thi Speaking 3 phần, hoặc dùng để xác nhận điều kiện mở khóa lên chặng ở Giai đoạn 5–6 (§2.4).

---

## 2. Khung sư phạm 6 giai đoạn, Placement Test & Barem chuẩn hóa

### 2.1 Bốn nền tảng khoa học ngôn ngữ
1. **Guided Learning Hours — GLH** (Cambridge English): A1 `90–100h`, A2 `180–200h`, B1 `350–400h`, B2 `500–600h`, C1 `700–800h`, C2 `1.000–1.200h`.
   - *Định vị trung thực:* Học 20 phút/ngày trên LinguaOS tương đương `~120 giờ/năm`, đóng góp **25–35% tổng GLH tích lũy** (phần còn lại đến từ giờ học chính khóa ở trường và tiếp xúc ngoại khóa). Sản phẩm đóng vai trò *"trợ lý lấp lỗ hổng phát âm, từ vựng và phản xạ nói mỗi ngày"*.
2. **Four Strands** (Paul Nation, 2007): Mặc định phân bổ thời lượng **25% Đầu vào dễ hiểu (Input) – 25% Đầu ra giao tiếp (Output) – 25% Học ngôn ngữ có chủ đích (Language-focused) – 25% Phát triển độ trôi chảy (Fluency)**. Cho phép Planner lệch trọng số có kiểm soát (ví dụ `20/30/25/25` cho gói IELTS Sprint giai đoạn nước rút) và bắt buộc lưu lý do vào `daily_tasks.rationale`.
3. **Ngưỡng họ từ vựng (Word Families)** (Nation, 2006): Cần `6.000–7.000` họ từ cho nghe hiểu thông thạo và `8.000–9.000` họ từ cho đọc hiểu học thuật.
4. **Yếu tố độ tuổi trong môi trường EFL** (Muñoz, 2006): Bắt đầu sớm ở bậc tiểu học chỉ phát huy ưu thế khi duy trì tần suất tiếp xúc giàu ngữ cảnh, không đứt quãng.

### 2.2 Ma trận 6 giai đoạn phát triển

| Giai đoạn & Độ tuổi | Khung CEFR / Mốc tham chiếu | GLH tích lũy | Quy mô họ từ | Barem mở khóa lên chặng |
|---|---|---|---|---|
| **GĐ 1: Lớp 3–5 (8–11)** | Pre-A1 → A2 (tương đương Flyers) | 180–200h | 600–1.200 | Đạt chuẩn bài mô phỏng cấp độ A2 (≥80%); phát âm rõ phụ âm cuối |
| **GĐ 2: Lớp 6–7 (11–13)** | A2 vững → B1 | 350–400h | 2.000–2.500 | Đạt ngưỡng tương đương B1 Preliminary Merit (≥153 điểm quy đổi) |
| **GĐ 3: Lớp 8–9 (13–15)** | B1 vững → B2 | 500–600h | 3.500–4.500 | Tương đương B2 First ≥160 hoặc bài thi thử định dạng IELTS đạt 5.5–6.0 đồng đều |
| **GĐ 4: Lớp 10–11 (15–17)** | B2 vững → C1 | 700–800h | 5.500–6.500 | Đề mô phỏng: Listening/Reading đạt chuẩn band 7.0; Writing & Speaking ≥ 6.5 |
| **GĐ 5–6: Lớp 12 & 18+** | C1 vững → cận C2 (mục tiêu 8.0) | 850–1.200h | 7.000–9.000 | 3 đề liên tiếp có **trung bình 4 kỹ năng ≥ 7.75** (làm tròn 8.0); L/R đạt chuẩn 8.0 theo đề; W ≥ 7.0; S ≥ 7.5 + xác nhận của Coach |

> [!NOTE]
> Mọi giao diện và báo cáo gửi phụ huynh phải ghi rõ cụm từ **"đề mô phỏng tương đương"** và **"điểm ước tính bởi AI"** — tuyệt đối không gây nhầm lẫn với kỳ thi hay chứng chỉ chính thức của Cambridge / IDP / British Council.

### 2.3 Quy tắc chấm & làm tròn chuẩn IELTS
- **Làm tròn điểm tổng (Overall Band):** Trung bình cộng 4 kỹ năng có phần thập phân `< 0.25` làm tròn xuống `.0`; từ `0.25` đến `< 0.75` quy về `.5`; từ `≥ 0.75` làm tròn lên số nguyên kế tiếp. Do đó, **trung bình `7.75` được làm tròn thành `8.0`** (đã sửa lỗi `7.875` của v1).
- **Bảng quy đổi Listening / Reading động:** Không gắn cứng `35/40`. Mỗi mã đề (`test_form_id`) và phân hệ (Academic vs General Training) tra cứu qua bảng `test_form_conversions`.
- **Trọng số Writing & Speaking:** Writing tính `(Task 1 + Task 2 × 2) / 3`, chấm riêng 4 tiêu chí cho từng Task (`Task Achievement` cho Task 1, `Task Response` cho Task 2, cùng `Coherence & Cohesion`, `Lexical Resource`, `Grammatical Range & Accuracy`). Speaking tính trung bình cộng 4 tiêu chí (`Fluency & Coherence`, `Lexical Resource`, `Grammatical Range & Accuracy`, `Pronunciation`). Toàn bộ rubric nội bộ được biên soạn diễn giải độc lập, không sao chép nguyên văn tài liệu có bản quyền.

### 2.4 Nguyên tắc hiển thị điểm AI & Điều kiện lên chặng
- Hiển thị kết quả dưới dạng **khoảng tin cậy** (ví dụ `6.5 – 7.0`) kèm độ tin cậy mô hình (`ai_confidence`).
- Lên chặng tự động ở GĐ 1–4 khi đạt ngưỡng 3 bài liên tiếp với `ai_confidence ≥ 0.75`. Riêng GĐ 5–6 yêu cầu thêm xác nhận từ Coach (qua BYOC hoặc 1 phiếu Coach Credit Pack).

### 2.5 Quy trình sản xuất học liệu chuẩn hóa
Khởi tạo nháp bằng LLM → Kiểm định tự động bằng script (đo chỉ số đọc hiểu, đối chiếu độ phủ từ vựng trên các bộ từ mở hợp lệ như **NGSL, NAWL, CEFR-J**) → Giáo viên biên tập & duyệt nội dung → Gắn thẻ kỹ năng (`skill_nodes`) → Hiệu chỉnh độ khó thực nghiệm từ dữ liệu làm bài ở giai đoạn Pilot. Ngân hàng học liệu khi ra mắt phải đủ sâu để **không lặp lại đề trong tối thiểu 8 tuần liên tục** ở mỗi chặng.

### 2.6 Kiểm tra xếp chặng đầu vào (Adaptive Placement Test)
Giải quyết bài toán "khởi đầu lạnh" (tránh bắt học sinh lớp 8 hoặc người đi làm IELTS 5.5 phải học từ Stage 1):
- **Placement v1 (Triển khai ngay ở Sprint 1 trên Web — 10 đến 15 phút):** Bài đánh giá thích ứng (Adaptive CAT đơn giản theo bậc CEFR A1 → C1) gồm 3 phần: (1) Nhận diện quy mô họ từ vựng theo dải tần suất, (2) Cấu trúc ngữ pháp cốt lõi, (3) Đọc & Nghe hiểu đoạn ngắn. Kết quả gán tự động `cefr_stage` (1–6), ước lượng `vocab_families_est` và **khởi tạo ngay 30–50 thẻ `fsrs_cards` đầu tiên** đúng vùng phát triển gần (ZPD) của người học.
- **Placement v2 (Bổ sung ở Sprint 2):** Thêm 3 phút hội thoại định hướng với Agent + 1 đoạn viết ngắn 120 từ cho hồ sơ có `goal = 'ielts'` để xác lập `estimated_band_low / high` ban đầu.

---

## 3. Kiến trúc hệ thống End-to-End

```mermaid
flowchart LR
  subgraph Edge["Thiết bị biên & Client"]
    Loa["Loa ESP32-S3 (AEC + WakeNet)"]
    PWA["Web App PWA (Next.js)"]
  end

  subgraph Transport["Tầng kết nối thoại (Chốt cuối Tuần 3)"]
    LK["LiveKit Server / Cloud"]
    GW["Audio WS Gateway (Phương án A2)"]
  end

  subgraph Core["Lõi Backend & AI (Python)"]
    API["FastAPI + RBAC Deps"]
    Agent["LiveKit Agent Worker (Luồng A)"]
    Queue["ARQ Workers (Luồng B)"]
    Realtime["Realtime Provider (Gemini / OpenAI)"]
    Azure["Azure Pronunciation API"]
  end

  subgraph Data["Tầng dữ liệu & Bộ nhớ"]
    PG[("PostgreSQL 16+ (FORCE RLS)")]
    RD[("Redis (Lua Quota + Queue)")]
    Eph[("Ephemeral Store (TTL 15m)")]
    Obj[("Archival Store (TTL 30-90d)")]
  end

  Loa -- "A1: WebRTC Opus" --> LK
  Loa -- "A2: WS/TLS Opus" --> GW --> LK
  PWA -- "WebRTC" --> LK
  PWA -- "REST / SSE" --> API
  LK <--> Agent
  Agent <--> Realtime
  Agent -- "Ghi tạm phân đoạn" --> Eph
  Agent -- "Đẩy job chấm" --> RD --> Queue
  Queue -- "Đọc & xóa ngay" --> Eph
  Queue --> Azure
  Queue --> PG
  Agent -- "Lưu bài thi (nếu có consent)" --> Obj
  Agent -- "Heartbeat 5s" --> RD
  API <--> PG
  API <--> RD
```

### 3.1 Lớp phần cứng biên (ESP32-S3) & Chiến lược PoC song song

**Cấu hình phần cứng chuẩn:** Vi điều khiển `ESP32-S3R8` (Dual-core LX7 240MHz, **512KB Internal SRAM**, 8MB Octal PSRAM, 16MB Flash), ADC thu âm `ES7210` (2 micro MEMS + 1 kênh tham chiếu loopback từ mạch khuếch đại loa cho thuật toán khử vọng AEC), DAC `ES8311` + Class-D Amp, WakeNet chạy nội bộ, vòng LED RGB trạng thái, nút nhấn đa năng và **công tắc gạt ngắt nguồn/đường tín hiệu analog của micro ở mức mạch điện** (kèm đèn LED đỏ báo tắt mic nối cứng phần cứng).

**Chiến lược đua song song giao thức truyền âm (Tuần 1 – Tuần 3):**
Điểm nghẽn lớn nhất trên ESP32-S3 không nằm ở 8MB PSRAM mà ở **512KB Internal SRAM** (nơi bắt buộc chứa DMA Wi-Fi/LWIP, ngữ cảnh mã hóa TLS/DTLS và stack hệ điều hành). Do đó, ngay từ Tuần 1 đội firmware chạy song song hai nhánh trên cùng bo mạch phát triển:
- **Nhánh A1 (Direct WebRTC):** Chạy trực tiếp LiveKit ESP32 WebRTC SDK (DTLS-SRTP + ICE + Opus) cùng bộ lọc âm thanh `ESP-SR AFE` (2-mic AEC + NS + WakeNet).
- **Nhánh A2 (Lightweight WS+Opus Gateway):** Thiết bị mở 1 kết nối WebSocket/TLS duy nhất truyền khung Opus 20ms lên dịch vụ **Lingua Audio Gateway** (Python/Go mỏng đặt cùng cụm với LiveKit Server để chuyển tiếp vào LiveKit Room). Nhánh này loại bỏ hoàn toàn gánh nặng ICE/DTLS/SCTP khỏi vi điều khiển.

**Ngưỡng nghiệm thu PoC phần cứng ở cuối Tuần 3 (Bắt buộc đạt đủ để qua cổng):**
1. Chạy hội thoại hai chiều liên tục **60 phút** (có bật AEC + 2 mic + WakeNet + mã hóa đường truyền):
   - Tải CPU trung bình hai nhân **< 70%**.
   - PSRAM còn trống **≥ 1 MB**.
   - **Internal Free Heap (`MALLOC_CAP_INTERNAL`) luôn ≥ 45 KB** và khối nhớ liên tục lớn nhất (`largest_free_block`) **≥ 24 KB** (chứng minh không rò rỉ hay phân mảnh RAM nội).
2. Tỷ lệ mất gói âm thanh **< 3%** trên mạng Wi-Fi gia đình tiêu chuẩn; tự động kết nối lại trong `< 3 giây` khi rớt mạng tạm thời.
3. Tỷ lệ đánh thức nhầm (False Wake) **< 1 lần/giờ** trong môi trường ồn sinh hoạt 55 dB; tỷ lệ nhận từ đánh thức đạt **≥ 90%** ở khoảng cách 1,5m.
4. Nếu cả hai nhánh đều đạt, ưu tiên nhánh có biên an toàn Internal SRAM cao hơn và thời gian bắt tay phiên nhanh hơn (< 800ms từ lúc đánh thức).

**Bảo mật & Trải nghiệm thiết bị biên:**
- Bật **Secure Boot v2 + Flash Encryption**; mỗi thiết bị nạp chứng chỉ `X.509` (hoặc khóa bất đối xứng riêng) tại xưởng, tuyệt đối không nhúng API key dùng chung vào firmware.
- Cập nhật **OTA phân vùng kép (A/B)** tự động quay lui (rollback) nếu bản mới không khởi động thành công sau 3 lần thử.
- **Chế độ mất mạng:** Phát tệp âm thanh lưu sẵn trong Flash thông báo mất kết nối Wi-Fi và hướng dẫn mở ứng dụng, không im lặng.
- **Nhắc học chủ động (Proactive Nudge):** Chỉ phát hiệu ứng sáng dịu trên đèn LED vào khung giờ đã hẹn (tôn trọng giờ yên tĩnh `quiet_from` – `quiet_to`), tuyệt đối không tự phát tiếng nói khi chưa được gọi, tự giảm tần suất nếu 3 ngày liên tiếp không có tương tác.

### 3.2 Lớp lõi AI hai luồng & Các cơ chế bảo vệ hệ thống

**a) Nhận diện hồ sơ & Chống dùng nhầm / dùng ké trên loa gia đình:**
- **Tuyệt đối không dùng nhận diện vân giọng (Voice Biometrics)** làm mặc định để tránh xử lý dữ liệu sinh trắc học nhạy cảm của trẻ em.
- **Thao tác chọn hồ sơ:** Nhấn ngắn nút vật lý trên loa để xoay vòng qua các hồ sơ hợp lệ (vòng LED đổi màu định danh + loa phát câu chào ngắn lưu sẵn theo tên hiển thị, ví dụ *"Chào Minh, mình bắt đầu nhé"*), hoặc bấm chọn từ Web App. Sau **5 phút không tương tác**, loa tự thoát về trạng thái `Idle` chưa gắn hồ sơ.
- **Ba lớp chống dùng ké hạn mức (anh/chị dùng sang hồ sơ của em):**
  1. *Khóa cứng ngữ cảnh & trần độ khó theo hồ sơ:* Hồ sơ Tiểu học (`kid`) bị khóa cứng vào kho chủ đề, từ vựng và tốc độ nói tiểu học, đồng thời tắt hoàn toàn chế độ luyện IELTS. Nếu người nói liên tục đưa chủ đề người lớn hoặc yêu cầu giải đề vượt cấp trên hồ sơ của bé, Agent lịch sự từ chối và nhắc bấm nút chuyển về đúng hồ sơ.
  2. *Cờ khóa bảo vệ tùy chọn (`require_app_unlock`):* Hồ sơ Người lớn / IELTS có thể bật tùy chọn yêu cầu mở khóa 1 chạm trên Web App trước khi nói trên loa (ngăn trẻ nhỏ bấm nhầm vào hồ sơ ôn thi của bố mẹ/anh chị).
  3. *Minh bạch nhật ký thời lượng:* Trang quản lý gói hiển thị biểu đồ thời điểm sử dụng phút thoại theo từng hồ sơ trong ngày (không hiển thị nội dung chữ riêng tư của thiếu niên/người lớn).

**b) Trừu tượng hóa nhà cung cấp & Bắt buộc nén ngữ cảnh (Context Compression):**
- Giao diện `RealtimeProvider` đóng gói Gemini Live, OpenAI Realtime và luồng dự phòng (STT → LLM → TTS chi phí thấp khi bật circuit breaker).
- **Quy tắc chống phình chi phí bậc hai:** Trong mọi phiên hội thoại kéo dài trên 3 phút, `RealtimeProvider` bắt buộc kích hoạt **Context Window Compression / Sliding Window** — chỉ giữ lại System Prompt + bản tóm tắt trạng thái học tập (`≤ 300 tokens`) + **6 đến 8 lượt thoại gần nhất**, cắt bỏ các khung token âm thanh cũ khỏi bộ nhớ ngữ cảnh.
- Ghi nhận chi phí thực tế từ metadata token đầu vào/đầu ra của nhà cung cấp vào cột `voice_sessions.cost_usd_micro` sau mỗi phiên.

**c) Cưỡng chế hạn mức phía Server & Cầu dao ngắt mạch (Circuit Breaker):**
- Agent gửi nhịp tim (heartbeat) mỗi **5 giây** vào Redis Lua script (§9.5): kiểm tra đồng thời hạn mức con của hồ sơ, hạn mức tổng của tài khoản trong ngày, và tự động chuyển phần vượt sang trừ vào **ví Top-up còn hạn** (nếu có).
- Khi cạn cả hạn mức ngày lẫn ví Top-up: Agent chờ kết thúc câu hiện tại, phát lời chào khép phiên tự nhiên và đóng phòng LiveKit (`end_reason = 'quota'`).
- Ngắt phiên tự động khi im lặng quá `20 giây` (`idle`) hoặc chạm trần thời lượng 1 phiên (`10 phút` với Tiểu học, `20 phút` với Thiếu niên/Người lớn).
- **Circuit Breaker toàn cục:** Nếu tổng chi phí trong ngày của toàn hệ thống chạm ngưỡng cảnh báo `DAILY_COST_BUDGET_USD`, hệ thống tự động nhắn cảnh báo khẩn cấp cho kỹ sư trực và chuyển các phiên thông thường sang cấu hình mô hình tiết kiệm.

**d) Examiner Mode là máy trạng thái xác định (Deterministic State Machine):**
Toàn bộ cấu trúc bài thi Speaking (Part 1: 4–5 phút; Part 2: 1 phút chuẩn bị + tối đa 2 phút nói độc thoại có bấm giờ cứng; Part 3: 4–5 phút thảo luận trừu tượng) được điều phối bởi bộ máy trạng thái Python phía Agent. LLM chỉ được sinh câu hỏi kế tiếp nằm trong khung chủ đề được cấp và **bị khóa quyền khen ngợi, sửa lỗi hay gợi ý từ vựng** trong suốt phiên thi.

**e) Cam kết độ trễ theo SLO thực tế:**
Thiết lập mục tiêu vận hành đo tại mạng gia đình Việt Nam: **p50 < 1,2 giây**, **p95 < 2,5 giây** tính từ thời điểm người học dứt câu (VAD end-of-speech) đến khi loa phát âm thanh phản hồi đầu tiên.

**f) Luồng B chấm phát âm & Kiến trúc lưu trữ âm thanh hai tầng:**
- Azure Pronunciation Assessment chỉ chấm điểm chi tiết từng âm vị khi bài tập **có văn bản tham chiếu** (đọc to câu/từ mục tiêu, shadowing). Trong hội thoại tự do không kịch bản, điểm phát âm chỉ dùng làm tín hiệu tham khảo độ rõ ràng để cập nhật `learner_skill_state`, và phải đi qua hàm ánh xạ hiệu chuẩn (§5.1) trước khi quy đổi sang tiêu chí Pronunciation của IELTS.
- **Tách bạch tuyệt đối 2 tầng lưu trữ âm thanh:**
  1. **Tầng 1 — Bộ đệm xử lý tạm thời (`ephemeral-audio/`, TTL cứng 15 phút):** Thuộc phạm vi đồng ý `voice_processing`. Agent ghi đoạn âm thanh cần chấm dưới dạng mã hóa vào kho đối tượng tạm (MinIO/R2), chỉ gửi khóa tham chiếu nhẹ qua hàng đợi ARQ. Worker Luồng B tải về chấm xong **bắt buộc xóa ngay trong khối `finally`**, kèm quy tắc vòng đời tự động quét xóa mọi tệp quá 15 phút. Tuyệt đối không truyền mảng byte âm thanh qua Redis.
  2. **Tầng 2 — Lưu trữ bài kiểm tra định kỳ (`exam-audio/`, TTL 30–90 ngày):** Chỉ kích hoạt cho các bài đánh giá/thi thử khi hồ sơ có đồng ý `audio_retention` còn hiệu lực, phục vụ học viên và Coach nghe lại đối chiếu.

**g) An toàn trẻ em & Minh bạch AI:**
- Bộ lọc đầu vào/đầu ra theo lứa tuổi; bộ lọc ẩn thông tin định danh cá nhân (số điện thoại, địa chỉ nhà, trường lớp cụ thể) trước khi lưu vào bản chép lời (transcript); cam kết hợp đồng với đối tác AI không sử dụng dữ liệu người học để huấn luyện mô hình chung.
- Loa giới thiệu rõ là trợ lý AI khi bắt đầu phiên; mọi nhận xét/bài mẫu do AI tạo trên ứng dụng đều gắn nhãn nhận diện theo Luật AI.

### 3.3 Ngăn xếp công nghệ đồng nhất

| Thành phần | Công nghệ lựa chọn | Lý do khóa thiết kế |
|---|---|---|
| **Web App / PWA** | Next.js (App Router) + TypeScript + Tailwind CSS | Tối ưu cho iPad/máy tính bảng và điện thoại; tránh phí cửa hàng ứng dụng; lưu ý hướng dẫn người dùng iOS *"Thêm vào Màn hình chính"* để nhận thông báo đẩy |
| **Backend API** | **FastAPI (Python 3.12+)** + SQLAlchemy 2.0 + Alembic | Đồng nhất một ngôn ngữ Python với Agent Worker, FSRS và pipeline chấm điểm |
| **Hàng đợi bất đồng bộ** | **ARQ + Redis** | Nhẹ, thuần `asyncio` của Python, tương thích tự nhiên với FastAPI |
| **Thuật toán lặp lại ngắt quãng** | **`py-fsrs` (chạy hoàn toàn phía Server)** | Nguồn chân lý duy nhất cho lịch ôn thẻ; tránh sai lệch múi giờ và gian lận phía client |
| **Cơ sở dữ liệu** | **PostgreSQL 16+** bật `FORCE ROW LEVEL SECURITY` | Cô lập dữ liệu đa tài khoản và kiểm soát quyền Coach ngay tại tầng cơ sở dữ liệu |
| **Lưu trữ đối tượng** | Cloudflare R2 / AWS S3 (mã hóa SSE, Lifecycle Rules) | Hỗ trợ tốt 2 rule vòng đời độc lập (`15 phút` cho vùng tạm và `30–90 ngày` cho bài thi) |
| **Kênh thông báo** | Zalo ZNS (mẫu duyệt trước) + Email dự phòng | Phù hợp thói quen phụ huynh Việt Nam |

### 3.4 Lược đồ PostgreSQL v2.2 (Đã vá lỗi RLS, bổ sung Top-up, Coach Pack & Placement)

Các nâng cấp quan trọng trong schema v2.2 so với v2.1:
1. Dùng hàm `app_current_account_id()` bọc `NULLIF(..., '')` để **không bị crash ép kiểu UUID** khi biến phiên rỗng trên connection pool, kèm `FORCE ROW LEVEL SECURITY`.
2. Thêm ràng buộc `UNIQUE (id, account_id)` trên `learner_profiles` và **denormalize `account_id` kèm khóa ngoại kép** xuống các bảng truy vấn tần suất cao (`fsrs_cards`, `fsrs_review_logs`, `daily_tasks`, `learner_skill_state`, `assessments`, `consents`, `voice_usage_daily`) giúp chính sách RLS chạy tốc độ `O(1)` không cần `JOIN` bảng cha.
3. Bổ sung bảng `voice_topup_packs`, `coach_credit_packs`, `placement_sessions`, `test_form_conversions`; mở rộng `payments` cho giao dịch mua lẻ và thêm chỉ mục chống trùng gói `subscriptions` đang hoạt động.
4. Chuẩn hóa hàm kiểm tra `< 16` tuổi bảo thủ theo tháng sinh (`is_profile_under_16`).

```sql
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ===== Hàm tiện ích ngữ cảnh RLS an toàn với Connection Pool =====
CREATE OR REPLACE FUNCTION app_current_account_id() RETURNS UUID AS $$
  SELECT NULLIF(current_setting('app.account_id', true), '')::uuid;
$$ LANGUAGE sql STABLE;

CREATE OR REPLACE FUNCTION app_current_coach_id() RETURNS UUID AS $$
  SELECT NULLIF(current_setting('app.coach_id', true), '')::uuid;
$$ LANGUAGE sql STABLE;

-- Quy tắc bảo thủ: coi là dưới 16 tuổi cho đến hết ngày cuối cùng của tháng sinh năm thứ 16
CREATE OR REPLACE FUNCTION is_under_16_conservative(b_year INT, b_month INT, ref_date DATE DEFAULT CURRENT_DATE)
RETURNS BOOLEAN AS $$
  SELECT ref_date <= (
    make_date(b_year + 16, COALESCE(b_month, 12), 1) + INTERVAL '1 month - 1 day'
  )::date;
$$ LANGUAGE sql IMMUTABLE;

-- ===== 1. Gói cước, Tài khoản & Thanh toán =====
CREATE TABLE plans (
  code TEXT PRIMARY KEY,                        -- 'individual', 'family', 'ielts_sprint'
  price_vnd INT NOT NULL,
  max_profiles INT NOT NULL,
  daily_voice_sec INT NOT NULL,
  features JSONB NOT NULL DEFAULT '{}'
);

CREATE TABLE accounts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,                  -- Argon2id (Sprint 1 Auth chính)
  owner_pin_hash TEXT NOT NULL,                 -- Argon2id (Step-up Auth)
  pin_failed_count INT NOT NULL DEFAULT 0,
  pin_locked_until TIMESTAMPTZ,
  timezone TEXT NOT NULL DEFAULT 'Asia/Ho_Chi_Minh',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE subscriptions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  plan_code TEXT NOT NULL REFERENCES plans(code),
  status TEXT NOT NULL CHECK (status IN ('trial', 'active', 'past_due', 'canceled')),
  current_period_end TIMESTAMPTZ NOT NULL,
  provider TEXT NOT NULL,                       -- 'payos', 'sepay', 'vnpay', 'momo'
  auto_renew BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- Chặn 1 tài khoản có nhiều hơn 1 gói đang hiệu lực cùng lúc
CREATE UNIQUE INDEX idx_subscriptions_one_active
  ON subscriptions (account_id) WHERE status IN ('trial', 'active', 'past_due');

CREATE TABLE payments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  subscription_id UUID REFERENCES subscriptions(id) ON DELETE SET NULL, -- NULL khi mua lẻ Top-up / Coach Pack
  order_type TEXT NOT NULL CHECK (order_type IN ('subscription', 'voice_topup', 'coach_pack', 'hardware')),
  amount_vnd INT NOT NULL CHECK (amount_vnd >= 0),
  provider TEXT NOT NULL,
  provider_txn_id TEXT NOT NULL,
  idempotency_key TEXT NOT NULL UNIQUE,
  invoice_no TEXT,
  paid_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE voice_topup_packs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  payment_id UUID UNIQUE REFERENCES payments(id),
  total_sec INT NOT NULL CHECK (total_sec > 0),
  remaining_sec INT NOT NULL CHECK (remaining_sec >= 0 AND remaining_sec <= total_sec),
  expires_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_topup_active ON voice_topup_packs (account_id, expires_at) WHERE remaining_sec > 0;

-- ===== 2. Hồ sơ người học & Đồng ý pháp lý =====
CREATE TABLE learner_profiles (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  profile_type TEXT NOT NULL CHECK (profile_type IN ('kid', 'teen', 'adult')),
  goal TEXT NOT NULL DEFAULT 'general' CHECK (goal IN ('general', 'ielts')),
  display_name TEXT NOT NULL,
  birth_year INT NOT NULL CHECK (birth_year BETWEEN 1920 AND 2025),
  birth_month INT NOT NULL CHECK (birth_month BETWEEN 1 AND 12),
  cefr_stage INT NOT NULL DEFAULT 1 CHECK (cefr_stage BETWEEN 1 AND 6),
  estimated_band_low NUMERIC(2,1),
  estimated_band_high NUMERIC(2,1),
  vocab_families_est INT NOT NULL DEFAULT 600,
  voice_sub_quota_sec INT,                      -- Hạn mức con trong gói Gia đình
  require_app_unlock BOOLEAN NOT NULL DEFAULT FALSE, -- Chống bấm nhầm hồ sơ người lớn trên loa
  share_with_owner BOOLEAN NOT NULL DEFAULT TRUE,
  placement_completed_at TIMESTAMPTZ,
  age_verified_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (id, account_id)                       -- Cho phép khóa ngoại kép từ các bảng con
);

CREATE TABLE consents (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL,
  learner_profile_id UUID NOT NULL,
  subject TEXT NOT NULL CHECK (subject IN ('child', 'guardian', 'self')),
  purpose TEXT NOT NULL CHECK (purpose IN (
    'voice_processing', 'audio_retention', 'cross_border',
    'weekly_report', 'coach_access', 'model_improvement'
  )),
  policy_version TEXT NOT NULL,
  granted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  withdrawn_at TIMESTAMPTZ,
  evidence JSONB NOT NULL,
  FOREIGN KEY (learner_profile_id, account_id)
    REFERENCES learner_profiles(id, account_id) ON DELETE CASCADE
);
CREATE INDEX idx_consents_active ON consents (learner_profile_id, purpose) WHERE withdrawn_at IS NULL;

-- ===== 3. Thiết bị & Lịch nhắc =====
CREATE TABLE devices (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID REFERENCES accounts(id) ON DELETE SET NULL,
  serial_hash TEXT UNIQUE NOT NULL,
  cert_fingerprint TEXT UNIQUE NOT NULL,
  firmware_version TEXT NOT NULL,
  transport_mode TEXT NOT NULL DEFAULT 'ws_opus' CHECK (transport_mode IN ('webrtc', 'ws_opus')),
  active_profile_id UUID REFERENCES learner_profiles(id) ON DELETE SET NULL,
  active_profile_expires_at TIMESTAMPTZ,
  led_color_map JSONB NOT NULL DEFAULT '{}',
  mic_muted_physical BOOLEAN NOT NULL DEFAULT FALSE,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'revoked', 'returned')),
  last_seen_at TIMESTAMPTZ
);

CREATE TABLE nudge_schedules (
  learner_profile_id UUID PRIMARY KEY,
  account_id UUID NOT NULL,
  nudge_time_local TIME NOT NULL DEFAULT '19:30',
  quiet_from TIME,
  quiet_to TIME,
  ignored_streak INT NOT NULL DEFAULT 0,
  enabled BOOLEAN NOT NULL DEFAULT TRUE,
  FOREIGN KEY (learner_profile_id, account_id)
    REFERENCES learner_profiles(id, account_id) ON DELETE CASCADE
);

-- ===== 4. Phiên thoại & Hạn mức =====
CREATE TABLE voice_sessions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL,
  learner_profile_id UUID NOT NULL,
  device_id UUID REFERENCES devices(id) ON DELETE SET NULL,
  mode TEXT NOT NULL CHECK (mode IN ('tutor', 'fluency', 'examiner', 'placement')),
  provider TEXT NOT NULL,
  context_compressed BOOLEAN NOT NULL DEFAULT TRUE,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  ended_at TIMESTAMPTZ,
  billed_plan_sec INT NOT NULL DEFAULT 0,
  billed_topup_sec INT NOT NULL DEFAULT 0,
  cost_usd_micro BIGINT NOT NULL DEFAULT 0,
  end_reason TEXT CHECK (end_reason IN ('quota', 'idle', 'max_len', 'user', 'circuit_breaker', 'error')),
  FOREIGN KEY (learner_profile_id, account_id)
    REFERENCES learner_profiles(id, account_id) ON DELETE CASCADE
);

CREATE TABLE voice_usage_daily (
  learner_profile_id UUID NOT NULL,
  account_id UUID NOT NULL,
  usage_date DATE NOT NULL,
  used_plan_sec INT NOT NULL DEFAULT 0,
  used_topup_sec INT NOT NULL DEFAULT 0,
  PRIMARY KEY (learner_profile_id, usage_date),
  FOREIGN KEY (learner_profile_id, account_id)
    REFERENCES learner_profiles(id, account_id) ON DELETE CASCADE
);
CREATE INDEX idx_voice_usage_account_date ON voice_usage_daily (account_id, usage_date);

-- ===== 5. Cố vấn (Coach: BYOC & LinguaOS Staff) + Ví phiếu chấm =====
CREATE TABLE coaches (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email TEXT UNIQUE NOT NULL,
  full_name TEXT NOT NULL,
  coach_type TEXT NOT NULL CHECK (coach_type IN ('external_byoc', 'lingua_staff')),
  verified_at TIMESTAMPTZ,                      -- Bắt buộc khác NULL với lingua_staff hoặc khi tiếp xúc hồ sơ <16t
  child_safety_signed_at TIMESTAMPTZ,
  active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE coach_grants (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  coach_id UUID NOT NULL REFERENCES coaches(id),
  account_id UUID NOT NULL,
  learner_profile_id UUID NOT NULL,
  scope TEXT[] NOT NULL DEFAULT '{read_progress}', -- read_progress | grade | assign_tasks | hear_audio
  expires_at TIMESTAMPTZ NOT NULL,
  revoked_at TIMESTAMPTZ,
  granted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  FOREIGN KEY (learner_profile_id, account_id)
    REFERENCES learner_profiles(id, account_id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX idx_coach_grants_active
  ON coach_grants (coach_id, learner_profile_id) WHERE revoked_at IS NULL;

CREATE TABLE coach_credit_packs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  payment_id UUID UNIQUE REFERENCES payments(id),
  total_credits INT NOT NULL CHECK (total_credits > 0),
  remaining_credits INT NOT NULL CHECK (remaining_credits >= 0 AND remaining_credits <= total_credits),
  expires_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ===== 6. Placement Test, Lộ trình Four Strands & FSRS =====
CREATE TABLE placement_sessions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL,
  learner_profile_id UUID NOT NULL,
  version TEXT NOT NULL DEFAULT 'v1_web_adaptive',
  responses_json JSONB NOT NULL DEFAULT '[]',
  assigned_stage INT CHECK (assigned_stage BETWEEN 1 AND 6),
  estimated_vocab_families INT,
  completed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  FOREIGN KEY (learner_profile_id, account_id)
    REFERENCES learner_profiles(id, account_id) ON DELETE CASCADE
);

CREATE TABLE vocab_items (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  lemma TEXT NOT NULL,
  pos TEXT,
  ipa TEXT,
  meaning_vi TEXT NOT NULL,
  example_sentence TEXT,
  cefr_level TEXT NOT NULL,
  source_list TEXT NOT NULL DEFAULT 'NGSL',     -- 'NGSL', 'NAWL', 'CEFR-J'
  family_rank INT
);

CREATE TABLE fsrs_cards (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL,
  learner_profile_id UUID NOT NULL,
  vocab_item_id UUID NOT NULL REFERENCES vocab_items(id),
  state SMALLINT NOT NULL DEFAULT 0,            -- 0 New, 1 Learning, 2 Review, 3 Relearning
  difficulty REAL NOT NULL DEFAULT 5.0,
  stability REAL NOT NULL DEFAULT 1.0,
  reps INT NOT NULL DEFAULT 0,
  lapses INT NOT NULL DEFAULT 0,
  last_review_at TIMESTAMPTZ,
  due_at TIMESTAMPTZ NOT NULL,
  UNIQUE (learner_profile_id, vocab_item_id),
  UNIQUE (id, account_id),
  FOREIGN KEY (learner_profile_id, account_id)
    REFERENCES learner_profiles(id, account_id) ON DELETE CASCADE
);
CREATE INDEX idx_fsrs_due ON fsrs_cards (learner_profile_id, due_at);

CREATE TABLE fsrs_review_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL,
  card_id UUID NOT NULL,
  rating SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 4),
  reviewed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  state_before SMALLINT,
  stability_before REAL,
  difficulty_before REAL,
  elapsed_days REAL,
  scheduled_days REAL,
  FOREIGN KEY (card_id, account_id) REFERENCES fsrs_cards(id, account_id) ON DELETE CASCADE
);

CREATE TABLE skill_nodes (
  id TEXT PRIMARY KEY,
  strand TEXT NOT NULL CHECK (strand IN ('input', 'output', 'language', 'fluency')),
  cefr_stage INT CHECK (cefr_stage BETWEEN 1 AND 6),
  parent_id TEXT REFERENCES skill_nodes(id)
);

CREATE TABLE learner_skill_state (
  learner_profile_id UUID NOT NULL,
  account_id UUID NOT NULL,
  skill_id TEXT NOT NULL REFERENCES skill_nodes(id),
  mastery REAL NOT NULL DEFAULT 0 CHECK (mastery BETWEEN 0 AND 1),
  confidence REAL NOT NULL DEFAULT 0,
  evidence_count INT NOT NULL DEFAULT 0,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (learner_profile_id, skill_id),
  FOREIGN KEY (learner_profile_id, account_id)
    REFERENCES learner_profiles(id, account_id) ON DELETE CASCADE
);

CREATE TABLE daily_tasks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL,
  learner_profile_id UUID NOT NULL,
  task_date DATE NOT NULL,
  strand TEXT NOT NULL CHECK (strand IN ('input', 'output', 'language', 'fluency')),
  title TEXT NOT NULL,
  duration_min INT NOT NULL CHECK (duration_min > 0),
  source TEXT NOT NULL DEFAULT 'ai_planner' CHECK (source IN ('ai_planner', 'coach')),
  rationale TEXT,
  completed BOOLEAN NOT NULL DEFAULT FALSE,
  FOREIGN KEY (learner_profile_id, account_id)
    REFERENCES learner_profiles(id, account_id) ON DELETE CASCADE
);
CREATE INDEX idx_daily_tasks_lookup ON daily_tasks (learner_profile_id, task_date);

-- ===== 7. Chấm điểm & Bảng quy đổi điểm đề thi =====
CREATE TABLE test_form_conversions (
  test_form_id TEXT NOT NULL,
  skill TEXT NOT NULL CHECK (skill IN ('listening', 'reading')),
  module TEXT NOT NULL DEFAULT 'academic' CHECK (module IN ('academic', 'general', 'cambridge_sim')),
  raw_score INT NOT NULL CHECK (raw_score BETWEEN 0 AND 40),
  band NUMERIC(2,1) NOT NULL,
  PRIMARY KEY (test_form_id, skill, raw_score)
);

CREATE TABLE assessments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL,
  learner_profile_id UUID NOT NULL,
  skill TEXT NOT NULL CHECK (skill IN ('listening', 'reading', 'writing', 'speaking')),
  test_form_id TEXT NOT NULL,
  raw_correct INT,
  raw_total INT,
  ai_band_low NUMERIC(2,1),
  ai_band_high NUMERIC(2,1),
  ai_confidence REAL,
  coach_id UUID REFERENCES coaches(id),
  coach_band NUMERIC(2,1),
  credit_pack_id UUID REFERENCES coach_credit_packs(id), -- Ghi nhận nếu dùng phiếu chấm lẻ
  criteria_json JSONB NOT NULL,
  rubric_version TEXT NOT NULL,
  model_version TEXT NOT NULL,
  archival_audio_key TEXT,                      -- Chỉ có khi consent 'audio_retention' hiệu lực
  audio_retain_until TIMESTAMPTZ,
  coach_note TEXT,
  status TEXT NOT NULL DEFAULT 'pending_review'
    CHECK (status IN ('pending_review', 'ai_graded', 'coach_reviewed', 'needs_regrade')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  FOREIGN KEY (learner_profile_id, account_id)
    REFERENCES learner_profiles(id, account_id) ON DELETE CASCADE
);

-- ===== 8. Kiểm toán & Yêu cầu xóa dữ liệu =====
CREATE TABLE audit_logs (
  id BIGSERIAL PRIMARY KEY,
  actor_type TEXT NOT NULL,
  actor_id UUID,
  account_id UUID,
  action TEXT NOT NULL,
  target_type TEXT,
  target_id UUID,
  at TIMESTAMPTZ NOT NULL DEFAULT now(),
  meta JSONB
);

CREATE TABLE deletion_requests (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL,
  learner_profile_id UUID NOT NULL,
  requested_by TEXT NOT NULL,
  requested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at TIMESTAMPTZ,
  scope TEXT NOT NULL CHECK (scope IN ('audio', 'transcripts', 'all')),
  FOREIGN KEY (learner_profile_id, account_id)
    REFERENCES learner_profiles(id, account_id) ON DELETE CASCADE
);

-- ===== Mẫu kích hoạt FORCE RLS chuẩn O(1) cho toàn bộ bảng đa thuê bao =====
-- Áp dụng đồng bộ cho: learner_profiles, consents, subscriptions, payments, voice_topup_packs,
-- coach_credit_packs, devices, nudge_schedules, voice_sessions, voice_usage_daily,
-- coach_grants, placement_sessions, fsrs_cards, fsrs_review_logs, learner_skill_state,
-- daily_tasks, assessments, deletion_requests.
ALTER TABLE learner_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE learner_profiles FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_owner_isolation ON learner_profiles
  USING (account_id = app_current_account_id())
  WITH CHECK (account_id = app_current_account_id());

CREATE POLICY coach_read_granted_profiles ON learner_profiles
  FOR SELECT USING (
    app_current_coach_id() IS NOT NULL AND EXISTS (
      SELECT 1 FROM coach_grants cg
      WHERE cg.learner_profile_id = learner_profiles.id
        AND cg.coach_id = app_current_coach_id()
        AND cg.revoked_at IS NULL
        AND cg.expires_at > now()
    )
  );
```

---

## 4. Thiết kế UI/UX & Ma trận phân quyền (RBAC)

### 4.1 Nguyên tắc giao diện đa lứa tuổi
- Tuân thủ hệ thống thiết kế tối giản theo chuẩn HIG: nền sáng `#F5F5F7` (hỗ trợ biến CSS sang Dark Mode), thẻ `#FFFFFF` bo góc `18px`, duy nhất một nút kêu gọi hành động chính (`#0071E3`, đạt chuẩn tương phản WCAG AA) trên mỗi màn hình, thanh điều hướng đáy ≤ 4 mục, vùng chạm tối thiểu `44×44px`, tôn trọng tùy chọn `Reduce Motion`.
- **Giao diện Tiểu học (`kid`):** Ưu tiên biểu tượng và âm thanh hướng dẫn, chữ lớn, không hiển thị đồng hồ đếm ngược gây căng thẳng, không chứa bất kỳ liên kết ngoài hay thông tin thanh toán nào.
- **Màn hình cổng "Hôm nay ai học?"**: Luôn hiển thị khi mở ứng dụng trên thiết bị dùng chung; chuyển qua lại giữa các hồ sơ người học không cần mật khẩu, nhưng bấm vào **Khu vực Chủ tài khoản / Phụ huynh** bắt buộc xác thực nâng bậc (Step-up Auth bằng mã PIN Argon2id ở Sprint 1 và bổ sung Passkey ở đầu Sprint 2).

### 4.2 Ma trận phân quyền 5 vai trò

> **Quy tắc an toàn phần cứng:** Công tắc gạt tắt micro vật lý trên thân loa **luôn khả dụng với mọi người** trong gia đình mà không cần quyền trên ứng dụng.

| Nhóm chức năng | Chủ tài khoản (Step-up Auth) | Bé L3–5 (`kid`) | Thiếu niên L6–11 (`teen`) | Người lớn / IELTS (`adult`) | Coach (`byoc` / `staff`) |
|---|---|---|---|---|---|
| Luyện nói với Loa, làm Placement & nhiệm vụ ngày | Toàn quyền | Cá nhân | Cá nhân | Cá nhân (có thể bật `require_app_unlock`) | Không |
| Xem tiến độ tổng hợp & giỏ thẻ FSRS | Cả nhà (hồ sơ `adult`: theo cờ `share_with_owner`) | Cá nhân | Cá nhân | Cá nhân | Chỉ hồ sơ được cấp (`read_progress`) |
| Xem **nội dung hội thoại chi tiết (transcript)** | `kid`: Có; `teen`: Chỉ xem tóm tắt chủ đề & cảnh báo an toàn | Không | Cá nhân | Chỉ bản thân | Chỉ bài thi khi có quyền `hear_audio` / `grade` |
| Chấm bài chuyên sâu & giao nhiệm vụ bổ trợ | Không | Không | Không | Không | Theo phạm vi `grade` / `assign_tasks` |
| Cài đặt Wi-Fi loa, lịch đèn nhắc, khóa mở loa | Toàn quyền | Khóa | Khóa | Tự bật/tắt `require_app_unlock` của mình | Khóa |
| Quản lý gói cước, mua Top-up / Coach Pack | Toàn quyền | Khóa | Khóa | Khóa (nếu không phải chủ TK) | Khóa |
| Cấp / rút đồng ý & Yêu cầu xóa dữ liệu | Toàn quyền cho hồ sơ `< 16` tuổi | Khóa | `< 16` tuổi: cần đồng ý kép cùng Chủ TK; `≥ 16` tuổi: tự quyết | Chỉ bản thân | Khóa |
| Mời / thu hồi quyền Coach | Toàn quyền cho hồ sơ `< 16` tuổi | Khóa | Khóa | Tự quyết cho hồ sơ của mình | Khóa |

**Quy tắc bảo vệ trẻ em khi có Coach tham gia:** Coach không có tính năng nhắn tin riêng 1–1 với hồ sơ `< 16` tuổi; mọi nhận xét bài làm đều hiển thị minh bạch trên màn hình của Phụ huynh và ghi vào `audit_logs`; Coach thuộc đội ngũ `lingua_staff` bắt buộc hoàn tất xác minh danh tính và ký cam kết bảo vệ trẻ em (`child_safety_signed_at IS NOT NULL`) trước khi hệ thống cho phép nhận bài.

---

## 5. Kiểm định chất lượng chấm điểm AI & Chỉ số vận hành

### 5.1 Quy trình hiệu chuẩn (Calibration) trước khi mở tính năng chấm điểm ở Sprint 2–3
1. **Xây dựng Bộ dữ liệu neo (Anchor Set):** Thu thập tối thiểu `150 bài Writing` và `100 mẫu Speaking` trải đều từ band `4.0` đến `8.5`, mỗi bài được **2 giám khảo độc lập** chấm mù theo 4 tiêu chí; bài lệch quá `0.5 band` phải có giám khảo thứ 3 phân xử.
2. **Ngưỡng cho phép phát hành (Release Gate):** Chạy pipeline AI trên bộ neo; chỉ hiển thị khoảng band điểm cho người dùng khi đạt **Quadratic Weighted Kappa (`QWK`) ≥ 0,70** và **sai số tuyệt đối trung bình (`MAE`) ≤ 0,5 band trên ≥ 90% mẫu**. Nếu chưa đạt ngưỡng, giao diện chỉ hiển thị nhận xét sửa lỗi chi tiết, ẩn con số band.
3. **Chấm đa mẫu có trích dẫn bằng chứng:** Writing lấy mẫu `3 lần` độc lập ở nhiệt độ thấp, lấy trung vị theo từng tiêu chí và bắt buộc trích câu văn gốc của học viên làm bằng chứng. Nếu độ lệch giữa các lần lấy mẫu `> 1.0 band` → hạ `ai_confidence`, gắn trạng thái `needs_regrade` và gợi ý học viên gửi BYOC Coach hoặc dùng phiếu chấm.
4. **Kiểm soát hồi quy & Trôi dạt điểm (Drift):** Mọi thay đổi prompt, rubric hay phiên bản LLM đều phải chạy lại tự động trên Bộ dữ liệu neo trong CI/CD trước khi lên production; hàng tuần lấy mẫu ngẫu nhiên 5% bài để đội QA nội bộ kiểm tra độ lệch.

### 5.2 Mục tiêu vận hành khởi điểm (SLO / KPI)

| Nhóm | Chỉ số đo lường | Ngưỡng mục tiêu |
|---|---|---|
| **Trải nghiệm thoại** | Độ trễ phản hồi đầu tiên `p50` / `p95` | `< 1,2 giây` / `< 2,5 giây` |
| **Độ tin cậy phiên** | Tỷ lệ phiên bị đứt gãy do lỗi kỹ thuật | `< 2%` |
| **Kinh tế đám mây** | Phí Realtime trung bình / phút thực đo (đã bật nén ngữ cảnh) | Theo dõi hàng ngày; không vượt dự toán quá `15%` |
| **Phần cứng biên** | Internal SRAM trống tối thiểu; Đánh thức nhầm; OTA thành công | `≥ 45 KB`; `< 1 lần/giờ`; `> 99%` |
| **Sư phạm & Gắn kết** | Hoàn thành nhiệm vụ ngày; Giữ chân tuần 4 (W4 Retention) | `≥ 60%`; `≥ 40%` |
| **Độ chính xác chấm AI** | `QWK` và `MAE` trên bộ neo & mẫu kiểm định tuần | `QWK ≥ 0,70`; `MAE ≤ 0,5` |

---

## 6. Danh mục tuân thủ pháp lý Việt Nam (Cập nhật 2026 — Chờ luật sư xác nhận)

| STT | Hạng mục pháp lý | Căn cứ trọng tâm năm 2026 | Yêu cầu thiết kế kỹ thuật & vận hành |
|---|---|---|---|
| 1 | **Bảo vệ dữ liệu cá nhân** | **Luật BVDLCN `91/2025/QH15`** (hiệu lực `01/01/2026`), **NĐ `356/2025/NĐ-CP`** (thay thế NĐ 13/2023) & chế tài xử phạt chuyên ngành | Ban hành Chính sách bảo mật theo biểu mẫu mới của NĐ 356; lưu bằng chứng đồng ý theo từng mục đích trong bảng `consents`; lập Hồ sơ đánh giá tác động xử lý DLCN (DPIA) và Hồ sơ đánh giá tác động chuyển DLCN ra nước ngoài (do gọi API máy chủ Gemini/Azure/LiveKit đặt ngoài VN) |
| 2 | **Dữ liệu trẻ em (`< 16` tuổi)** | Quy định bảo vệ trẻ em dưới 16 tuổi: trẻ từ đủ 7 tuổi đến dưới 16 tuổi yêu cầu **đồng ý kép của cả trẻ và cha/mẹ/người giám hộ** | Dùng hàm `is_under_16_conservative` áp dụng đồng ý kép cho toàn bộ hồ sơ dưới 16 tuổi (bao gồm cả nhóm Thiếu niên L6–10); chặn cứng API mở phòng thoại (`403`) nếu thiếu 1 trong 2 bản ghi đồng ý; nút rút đồng ý & xóa dữ liệu thực thi ngay |
| 3 | **Dữ liệu sinh trắc học** | Nhóm dữ liệu cá nhân nhạy cảm | Không thu thập hay trích xuất vector vân giọng (voiceprint) để định danh |
| 4 | **Luật Trí tuệ nhân tạo** | **Luật AI `134/2025/QH15`** (hiệu lực `01/03/2026`), **NĐ `142/2026/NĐ-CP`** & **QĐ `33/2026/QĐ-TTg`** (danh mục AI rủi ro cao, có lĩnh vực đánh giá giáo dục) | Tham vấn luật sư để phân loại cấp độ rủi ro; thiết kế hạ giảm rủi ro ngay từ đầu: kết quả chỉ phục vụ tự học tại nhà (không dùng xét tuyển/cấp bằng), hiển thị khoảng ước tính, lưu vết phiên bản mô hình/rubric, có kênh con người kiểm tra (Coach), gắn nhãn âm thanh/văn bản do AI sinh |
| 5 | **Nhập khẩu & Hợp quy vô tuyến / EMC** | Quy chuẩn kỹ thuật quốc gia về thiết bị thu phát vô tuyến 2.4GHz/BLE và tương thích điện từ (thuộc thẩm quyền Bộ KH&CN sau hợp nhất) | Khởi động làm việc với phòng thử nghiệm được chỉ định ngay từ **Tuần 1**; kiểm tra khả năng tận dụng báo cáo đo CE/FCC của nhà máy OEM và thực hiện đo kiểm, công bố hợp quy, dán tem **CR** + nhãn phụ tiếng Việt (NĐ `111/2021`) trước khi lưu thông lô hàng đầu tiên |
| 6 | **Thương mại điện tử & Bảo vệ người tiêu dùng** | Quy định thông báo/đăng ký website TMĐT bán hàng & Luật Bảo vệ quyền lợi người tiêu dùng | Hoàn tất thủ tục thông báo website TMĐT trước khi mở thanh toán; công khai rõ điều khoản dùng thử, chính sách hoàn trả/bảo hành 12 tháng, quy hạn sử dụng 60 ngày của ví Top-up |
| 7 | **Quảng cáo, Bản quyền & Nhãn hiệu** | Luật Sở hữu trí tuệ & Luật Quảng cáo | Không quảng cáo cam kết đầu ra *"đảm bảo đạt 8.0"*; không sử dụng logo hay đề thi gốc của IELTS/Cambridge; tự biên soạn học liệu từ nguồn từ vựng mở |

---

## 7. Lộ trình xây dựng 16 tuần (3 luồng song song)

| Luồng công việc | Sprint 1 (Tuần 1–4) | Sprint 2 (Tuần 5–8) | Sprint 3 (Tuần 9–16) |
|---|---|---|---|
| **A. Phần mềm & AI** | Monorepo, FastAPI + PG (`FORCE RLS`), Email+Password + Step-up PIN, Hồ sơ + Đồng ý kép `<16t`, **Placement Test v1**, Planner Four Strands, `py-fsrs`, Quota Redis Lua (có Top-up), Thanh toán QR (PayOS/SePay), Xóa dữ liệu | **WebAuthn Passkey (`S2-01`)**; LiveKit Agent + `RealtimeProvider` (bật nén ngữ cảnh); Tutor/Fluency + Examiner State Machine; Bộ đệm tạm TTL 15p + Luồng B Azure; Placement v2; **Pilot Web 30–50 học viên** | Cổng BYOC Coach + Mua gói phiếu chấm (`coach_credit_packs`); Hiệu chuẩn chấm điểm trên Bộ dữ liệu neo (§5.1); Thông báo Zalo ZNS; Tối ưu giá & hạn mức từ số liệu Pilot |
| **B. Phần cứng ESP32-S3** | **PoC song song Nhánh A1 (WebRTC) vs Nhánh A2 (WS+Opus Gateway)** trên kit ESP32-S3R8; đo Internal SRAM & AEC; chốt phương án cuối Tuần 3; chọn nhà máy OEM | Dựng 20–50 mạch mẫu EVT/DVT; BLE Provisioning cấu hình Wi-Fi từ App; chứng chỉ thiết bị riêng; OTA A/B; công tắc ngắt mic phần cứng | **Cổng Go/No-Go Tuần 10** → Đặt MOQ 300–500 chiếc; kiểm thử độ bền chạy liên tục 72 giờ; Pilot thực tế tại 20 hộ gia đình |
| **C. Pháp lý & Học liệu** | Luật sư rà soát §6, soạn Chính sách bảo mật NĐ 356 + DPIA; gửi mẫu hỏi thủ tục đo kiểm hợp quy; biên soạn học liệu 4 tuần đầu + ngân hàng câu hỏi Placement v1 | Nộp hồ sơ đánh giá chuyển dữ liệu xuyên biên giới; ký phụ lục DPA với nhà cung cấp cloud; xây dựng **Bộ dữ liệu neo 250 bài** cùng giám khảo | Hoàn tất đo kiểm, công bố hợp quy + tem CR, thông báo bộ công thương website TMĐT, hoàn thiện học liệu đủ 8 tuần không trùng lặp |

---

## 8. Sổ đăng ký rủi ro & Biện pháp giảm thiểu

| Rủi ro trọng yếu | Xác suất | Tác động | Cơ chế khóa rủi ro trong v2.2 |
|---|---|---|---|
| Phí Realtime API đội vọt ở các phiên nói dài 15–20 phút | Cao | Cao | Bắt buộc bật nén cửa sổ ngữ cảnh (§3.2b), định giá IELTS Sprint 549k/25p, theo dõi `cost_usd_micro` từng phiên + Circuit Breaker ngày |
| Lỗi tràn/phân mảnh **Internal SRAM** trên ESP32-S3 khi chạy WebRTC + AEC | Trung bình–Cao | Cao | Đua song song nhánh nhẹ **WS+Opus Gateway** ngay từ Tuần 1; đặt ngưỡng cứng `MALLOC_CAP_INTERNAL ≥ 45KB` ở Tuần 3 |
| Chi phí nhân sự Coach ăn mòn biên lợi nhuận thuê bao | Cao (ở v2.1) | Cao | Tách hoàn toàn khỏi gói cơ bản: dùng **BYOC miễn phí + Bán lẻ gói phiếu chấm có biên gộp ~45–50%** (§1.7) |
| Trừ nhầm hạn mức cả gia đình hoặc anh/chị dùng ké hồ sơ của em | Trung bình | Trung bình | Sửa Lua script Redis kiểm tra trước khi cộng (§9.5); khóa trần chủ đề theo hồ sơ + cờ `require_app_unlock` |
| Vi phạm quy định dữ liệu trẻ em `< 16` tuổi hoặc lưu âm thanh quá hạn | Thấp | Rất cao | Hàm tính tuổi bảo thủ đến cuối tháng sinh; chặn cứng ở middleware + RLS; tách vùng đệm tạm `TTL 15 phút` xóa ngay sau chấm |
| Điểm AI chấm chênh lệch gây phản ứng tiêu cực từ người học IELTS | Trung bình | Cao | Kiểm định qua Bộ dữ liệu neo (`QWK ≥ 0,70`), chỉ hiện khoảng điểm ước tính, bắt buộc trích dẫn câu gốc |

---

## 9. BUILD PACK — Sẵn sàng triển khai Sprint 1

### 9.1 Cấu trúc Monorepo chuẩn

```text
linguaos/
├─ apps/
│  ├─ web/              # Next.js (App Router) + TypeScript + Tailwind + PWA
│  ├─ api/              # FastAPI + SQLAlchemy 2.0 (asyncpg) + Alembic + ARQ workers
│  ├─ agent/            # LiveKit Agents (Python): Tutor / Fluency / Examiner State Machine
│  └─ audio-gateway/    # Dịch vụ mỏng WS/TLS Opus <-> LiveKit Room (phục vụ PoC Nhánh A2)
├─ packages/
│  └─ api-client/       # Sinh tự động TypeScript SDK từ OpenAPI của FastAPI
├─ firmware/            # ESP-IDF (nhánh poc-webrtc và poc-ws-opus chạy ở Tuần 1-3)
├─ infra/
│  ├─ docker-compose.yml   # postgres:16, redis:7, minio (2 bucket lifecycle), livekit-server
│  └─ scripts/
└─ docs/
   ├─ linguaos_master_blueprint_v2_2.md
   └─ adr/                 # Architecture Decision Records
```

### 9.2 Dữ liệu khởi tạo (Seed) gói cước & gói mua lẻ

```sql
INSERT INTO plans (code, price_vnd, max_profiles, daily_voice_sec, features) VALUES
 ('individual',   299000, 1, 1200, '{"examiner_mode":false,"deep_phoneme":false,"monthly_mock_tests":1,"weekly_report":false}'),
 ('family',       449000, 3, 2100, '{"examiner_mode":true,"deep_phoneme":false,"monthly_mock_tests":1,"weekly_report":true,"default_sub_quota_sec":{"kid":900,"teen":900,"adult":1200}}'),
 ('ielts_sprint', 549000, 1, 1500, '{"examiner_mode":true,"deep_phoneme":true,"monthly_mock_tests":4,"weekly_report":true}');
```

### 9.3 Backlog Sprint 1 (Tuần 1–4: 15 Ticket đã tinh chỉnh khối lượng)

> **Lưu ý phân bổ:** Đã tách `WebAuthn Passkey` sang đầu Sprint 2 (`S2-01`) để đội kỹ thuật tập trung hoàn thành trọn vẹn lõi dữ liệu, bảo mật RLS, đồng ý kép, vòng lặp học FSRS + Placement v1 và bộ đếm hạn mức chuẩn trong 4 tuần đầu.

| ID | Hạng mục công việc | Tiêu chí nghiệm thu bắt buộc (Acceptance Criteria) |
|---|---|---|
| **S1-01** | Khởi tạo monorepo, CI (ruff, mypy, pytest, eslint), `docker-compose.yml` | `docker compose up -d` lên đủ Postgres 16, Redis 7, MinIO; pipeline CI chạy xanh |
| **S1-02** | Migration toàn bộ Schema §3.4 + hàm SQL tiện ích + seed `plans` | `alembic upgrade head` & `downgrade base` sạch; test ràng buộc khóa ngoại kép & partial unique index của `subscriptions` |
| **S1-03** | Auth chủ tài khoản: Đăng ký/Đăng nhập Email + Mật khẩu (`Argon2id`) + thiết lập PIN (`Argon2id`) | Mật khẩu và PIN băm bằng Argon2id; nhập sai PIN 5 lần khóa tăng dần (`pin_locked_until`); JWT access/refresh chuẩn |
| **S1-04** | Step-up Auth bằng mã PIN chủ tài khoản | Cấp token ngắn hạn (`5 phút`) khi đúng PIN; các API đổi gói, xóa dữ liệu, xem transcript `kid`, quản lý consent trả `403` nếu thiếu step-up token |
| **S1-05** | CRUD Hồ sơ người học (`kid/teen/adult`) + cờ `require_app_unlock` | Chặn tạo vượt `plans.max_profiles`; tự gán `voice_sub_quota_sec` mặc định cho gói Gia đình |
| **S1-06** | Luồng Đồng ý pháp lý (`consents`) + hàm tuổi bảo thủ `< 16` | Hồ sơ sinh tháng `11/2010` kiểm tra ngày `29/11/2026` vẫn tính là `< 16` tuổi → bắt buộc đủ cả 2 bản ghi `child` và `guardian` mới mở khóa API thoại; rút đồng ý có hiệu lực tức thì |
| **S1-07** | Kích hoạt `FORCE ROW LEVEL SECURITY` toàn bộ bảng đa thuê bao | Bộ test tích hợp chạy bằng database role của ứng dụng (không phải superuser): Tài khoản A truy vấn/sửa/xóa bất kỳ bảng con nào của Tài khoản B đều trả về `0 dòng` hoặc lỗi quyền; biến phiên rỗng `''` không gây lỗi UUID |
| **S1-08** | Giao diện cổng *"Hôm nay ai học?"* + Chuyển hồ sơ trên Web PWA | Chuyển giữa các hồ sơ học viên mượt mà; vào khu vực Phụ huynh/Chủ tài khoản bật hộp thoại nhập PIN Step-up |
| **S1-09** | Động cơ FSRS phía Server (`py-fsrs`): `GET /fsrs/due`, `POST /fsrs/review` | Ghi đầy đủ `fsrs_review_logs`; tính chính xác `stability`, `difficulty`, `due_at` theo múi giờ tài khoản |
| **S1-10** | Bộ lập kế hoạch học ngày (Planner v0) theo Four Strands | Sinh `daily_tasks` khớp quỹ thời gian mục tiêu của hồ sơ, đúng tỷ lệ 4 nhánh (±5%) và lưu `rationale` khi điều chỉnh trọng số cho mục tiêu IELTS |
| **S1-11** | Dịch vụ Hạn mức thoại (Redis Lua chuẩn §9.5 + rơi sang ví `voice_topup_packs`) | Chạy 1.000 nhịp tim đồng thời không vượt trần; **khi 1 hồ sơ bị từ chối tuyệt đối không làm tăng bộ đếm của tài khoản chung**; hết phút ngày tự trừ sang gói Top-up gần hết hạn nhất; tự nạp lại từ `voice_usage_daily` nếu Redis trống |
| **S1-12** | Thanh toán VietQR (`PayOS` hoặc `SePay`) cho Gói cước & Mua lẻ Top-up | Xử lý webhook có chữ ký bảo mật + `idempotency_key` (bắn lại 10 lần chỉ cộng tiền/phút đúng 1 lần) |
| **S1-13** | Quyền xóa dữ liệu (`deletion_requests`) + Nhật ký kiểm toán (`audit_logs`) | Thực thi xóa theo phạm vi `audio | transcripts | all` trên cả DB và Object Storage, ghi nhận đầy đủ vào `audit_logs` |
| **S1-14** | Thư viện tính điểm IELTS (`Decimal`) & tra bảng `test_form_conversions` | Vượt qua toàn bộ vector kiểm thử làm tròn (`7.75 → 8.0`, `7.375 → 7.5`, `6.25 → 6.5`) và quy đổi điểm thô theo mã đề |
| **S1-15** | **Adaptive Placement Test v1 trên Web (10–15 phút)** | Luồng câu hỏi thích ứng Từ vựng/Ngữ pháp/Đọc-Nghe ngắn → cập nhật `cefr_stage`, `vocab_families_est` và tự động khởi tạo 30–50 thẻ `fsrs_cards` đầu tiên phù hợp trình độ |

### 9.4 Hợp đồng API cốt lõi (REST OpenAPI)

| Nhóm | Endpoint chính | Quy tắc kiểm quyền & Ghi chú |
|---|---|---|
| **Auth** | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /owner/step-up` | `step-up` xác minh PIN Argon2id, trả token hiệu lực 5 phút |
| **Hồ sơ** | `GET /profiles`, `POST /profiles`, `PATCH /profiles/{id}` | Tạo/sửa cấu hình hạn mức con yêu cầu Step-up; `adult` tự bật/tắt `require_app_unlock` và `share_with_owner` |
| **Placement** | `POST /profiles/{id}/placement/start`, `POST /profiles/{id}/placement/answer` | Trả câu hỏi thích ứng tiếp theo hoặc kết quả xếp chặng cuối cùng + giỏ thẻ FSRS |
| **Đồng ý** | `POST /profiles/{id}/consents`, `DELETE /profiles/{id}/consents/{cid}` | Ghi nhận `policy_version`, `evidence`; xóa đồng nghĩa cập nhật `withdrawn_at = now()` |
| **Gói & Ví** | `GET /me/usage`, `POST /checkout/qr`, `POST /webhooks/payment/{provider}` | `usage` trả số giây còn lại của hồ sơ, cả nhà, số giây ví Top-up và số phiếu Coach |
| **Thiết bị** | `POST /devices/claim`, `PUT /devices/{id}/active-profile`, `POST /devices/{id}/session-token` | Xác thực bằng mTLS / chữ ký chứng chỉ thiết bị; kiểm tra `require_app_unlock` trước khi mở phiên trên loa |
| **Thoại nội bộ** | `POST /internal/voice/start`, `POST /internal/voice/heartbeat`, `POST /internal/voice/end` | Chỉ gọi nội bộ từ Agent Worker; thực thi Lua script hạn mức và chốt `cost_usd_micro` |
| **Học tập** | `GET /profiles/{id}/tasks/today`, `PATCH /tasks/{tid}`, `GET /profiles/{id}/fsrs/due`, `POST /fsrs/review` | Toàn bộ truy vấn đi qua dependency kiểm quyền hồ sơ + RLS tầng DB |
| **Dữ liệu** | `POST /profiles/{id}/deletion-requests` | Bắt buộc Step-up Auth (hoặc chính chủ hồ sơ `≥ 16` tuổi) |

### 9.5 Mã nguồn chuẩn tham chiếu (Đã kiểm증 logic)

**1) Hàm kiểm tra dưới 16 tuổi bảo thủ & Làm tròn điểm tổng IELTS (`Python`):**

```python
import calendar
from datetime import date
from decimal import Decimal


def is_under_16_conservative(birth_year: int, birth_month: int, today: date) -> bool:
    """Coi là dưới 16 tuổi cho đến hết ngày cuối cùng của tháng sinh vào năm thứ 16."""
    sixteenth_year = birth_year + 16
    last_day = calendar.monthrange(sixteenth_year, birth_month)[1]
    cutoff = date(sixteenth_year, birth_month, last_day)
    return today <= cutoff


def ielts_overall(bands: list[float | str | Decimal]) -> Decimal:
    """Trung bình 4 kỹ năng: .25 -> .5, .75 -> số nguyên kế tiếp."""
    if len(bands) != 4:
        raise ValueError("Phải có đúng 4 điểm kỹ năng")
    avg = sum(Decimal(str(b)) for b in bands) / Decimal(4)
    whole = int(avg)
    frac = avg - Decimal(whole)
    if frac < Decimal("0.25"):
        return Decimal(whole).quantize(Decimal("0.0"))
    if frac < Decimal("0.75"):
        return Decimal(whole) + Decimal("0.5")
    return Decimal(whole + 1).quantize(Decimal("0.0"))


# Kiểm thử bắt buộc
assert is_under_16_conservative(2010, 11, date(2026, 11, 29)) is True
assert is_under_16_conservative(2010, 11, date(2026, 12, 1)) is False
assert ielts_overall([8.0, 8.0, 7.5, 7.5]) == Decimal("8.0")  # 7.75 -> 8.0
assert ielts_overall([7.5, 7.5, 7.5, 7.0]) == Decimal("7.5")  # 7.375 -> 7.5
assert ielts_overall([6.5, 6.5, 6.0, 6.0]) == Decimal("6.5")  # 6.25 -> 6.5
```

**2) Redis Lua Script cưỡng chế hạn mức nguyên tử — Không trừ oan & Tự rơi sang ví Top-up (`Lua`):**

> Trước khi gọi script lần đầu trong ngày (hoặc khi `EXISTS` báo thiếu key do Redis vừa khởi động lại), tầng ứng dụng đọc `voice_usage_daily` + tổng `remaining_sec` từ `voice_topup_packs` còn hạn để khởi tạo giá trị chuẩn với cờ `NX`.

```lua
-- KEYS[1] = quota:profile:{profile_id}:{local_date}   (giây đã dùng từ gói ngày của hồ sơ)
-- KEYS[2] = quota:account:{account_id}:{local_date}   (giây đã dùng từ gói ngày của cả tài khoản)
-- KEYS[3] = quota:topup:{account_id}                  (tổng giây còn lại trong ví Top-up chưa hết hạn)
-- ARGV[1] = consumed_sec (ví dụ: 5)
-- ARGV[2] = profile_daily_limit_sec
-- ARGV[3] = account_daily_limit_sec
-- ARGV[4] = ttl_sec (ví dụ: 172800 = 48 giờ)
-- Trả về: {allowed (1|0), used_from_plan_sec, used_from_topup_sec}

local consumed = tonumber(ARGV[1])
local p_limit  = tonumber(ARGV[2])
local a_limit  = tonumber(ARGV[3])
local ttl      = tonumber(ARGV[4])

local p_used   = tonumber(redis.call('GET', KEYS[1]) or '0')
local a_used   = tonumber(redis.call('GET', KEYS[2]) or '0')
local topup    = tonumber(redis.call('GET', KEYS[3]) or '0')

-- Khả năng còn lại trong gói ngày = min(còn lại của hồ sơ, còn lại của cả tài khoản)
local p_rem    = math.max(0, p_limit - p_used)
local a_rem    = math.max(0, a_limit - a_used)
local plan_rem = math.min(p_rem, a_rem)

if plan_rem + topup < consumed then
  -- KHÔNG chạm vào bất kỳ bộ đếm nào khi từ chối!
  return {0, 0, 0}
end

local from_plan  = math.min(consumed, plan_rem)
local from_topup = consumed - from_plan

if from_plan > 0 then
  redis.call('INCRBY', KEYS[1], from_plan)
  redis.call('EXPIRE', KEYS[1], ttl)
  redis.call('INCRBY', KEYS[2], from_plan)
  redis.call('EXPIRE', KEYS[2], ttl)
end

if from_topup > 0 then
  redis.call('DECRBY', KEYS[3], from_topup)
end

return {1, from_plan, from_topup}
```

### 9.6 Định nghĩa hoàn thành (Definition of Done) cho mọi Ticket
1. **Kiểm thử tự động:** Đầy đủ unit test và integration test; mọi tính năng đụng đến dữ liệu trẻ em phải có test case chứng minh **thiếu đồng ý kép → bị chặn `403`**; mọi bảng mới phải có test chứng minh **RLS chặn đọc/ghi chéo tài khoản**.
2. **Bảo vệ dữ liệu trên nhật ký hệ thống:** Không ghi nội dung hội thoại, họ tên trẻ em, email hay mã PIN vào `stdout`/log tập trung.
3. **Toàn vẹn cơ sở dữ liệu:** Mọi bản migration Alembic chạy trơn tru cả hai chiều `upgrade` và `downgrade`.
4. **Tài liệu hóa quyết định:** Mọi thay đổi về giao thức phần cứng, nhà cung cấp AI hoặc công thức tính điểm đều được lưu lại trong `docs/adr/`.

---

## Phụ lục A. Tóm tắt các nâng cấp từ v1 → v2.1 (Giữ nguyên lịch sử)
- Cập nhật căn cứ pháp lý dữ liệu cá nhân sang Luật `91/2025/QH15` + NĐ `356/2025` và bổ sung Luật AI `134/2025/QH15`.
- Mở rộng đồng ý kép cho toàn bộ người học dưới 16 tuổi; thêm phân loại hồ sơ `teen` và nâng RBAC lên 5 vai trò.
- Tính lại biên gộp phần cứng (`568k`) và thuê bao ở mức dùng 100% quota; nâng gói IELTS Sprint lên `549k / 25 phút`, rút dùng thử xuống 7 ngày.
- Sửa công thức làm tròn IELTS 8.0 (`≥ 7.75`), bỏ gắn cứng `35/40`, chuyển Examiner Mode sang máy trạng thái xác định, đồng nhất backend về Python (`FastAPI` + `py-fsrs`).

---

## Phụ lục B. Nhật ký nâng cấp & vá lỗi kỹ thuật từ v2.1 → v2.2

| # | Điểm nghẽn / Lỗi trong v2.1 | Giải pháp đã khóa trong v2.2 |
|---|---|---|
| 1 | **Lỗi Lua script Redis (§9.5)** gọi `INCRBY` trước khi kiểm tra trần làm trừ oan hạn mức cả nhà khi 1 hồ sơ bị `DENY`, thiếu `EXPIRE` và chưa nối với ví Top-up | Viết lại Lua script nguyên tử: đọc `GET` kiểm tra khả năng chi trả trước, tính toán phần rơi sang ví Top-up, chỉ `INCRBY`/`DECRBY` khi đủ điều kiện, gắn TTL 48h |
| 2 | **Chi phí Realtime API phình bậc hai** ở các phiên dài 15–20 phút do cộng dồn token âm thanh các lượt cũ | Bắt buộc bật **Context Window Compression / Sliding Window** trong `RealtimeProvider` + lưu cờ kiểm chứng vào `voice_sessions` |
| 3 | **Điểm mù phần cứng ESP32-S3**: chỉ đo PSRAM mà bỏ sót **Internal SRAM (512KB)**; đợi hết Tuần 3 mới làm Plan B | Đua song song từ Tuần 1 giữa **Nhánh A1 (WebRTC)** và **Nhánh A2 (WS+Opus qua Audio Gateway)**; đặt ngưỡng cứng `MALLOC_CAP_INTERNAL ≥ 45KB` |
| 4 | **Mâu thuẫn "không lưu âm thanh thô" với Luồng B bất đồng bộ** | Tách bạch **Tầng 1: Bộ đệm xử lý tạm (`TTL 15 phút`, xóa ngay trong `finally`)** và **Tầng 2: Lưu trữ bài thi định kỳ (`TTL 30–90 ngày`, cần consent riêng)** |
| 5 | **Lỗi PostgreSQL RLS & thiếu bảng thương mại**: `''::uuid` gây lỗi runtime; thiếu `FORCE RLS`; bảng con phải `JOIN` chậm; thiếu bảng Top-up | Thêm `app_current_account_id()` bọc `NULLIF`, bật `FORCE RLS`, dùng khóa ngoại kép `(learner_profile_id, account_id)` chạy RLS `O(1)`, thêm `voice_topup_packs`, `coach_credit_packs`, partial unique index cho `subscriptions` |
| 6 | **Xác định `< 16` tuổi thiếu ngày sinh (`birth_day`)** gây vùng xám vào đúng tháng sinh nhật thứ 16 | Ban hành hàm `is_under_16_conservative`: coi là dưới 16 tuổi cho đến hết ngày cuối cùng của tháng sinh năm thứ 16 |
| 7 | **Chưa hạch toán chi phí nhân sự Coach** trong gói thuê bao (dễ làm âm biên lợi nhuận gói IELTS) | Chốt mô hình **BYOC miễn phí + Bán lẻ gói phiếu chấm (`coach_credit_packs`)**; gói thuê bao chỉ gồm AI chấm (5% lấy mẫu thuộc quỹ QA nội bộ) |
| 8 | **Thiếu Placement Test đầu vào, nguy cơ dùng ké hồ sơ trên loa & quá tải Sprint 1** | Bổ sung **Placement Test thích ứng v1 (`S1-15`)** ngay ở Sprint 1; thêm khóa trần chủ đề + cờ `require_app_unlock` trên loa; dời `WebAuthn Passkey` sang đầu Sprint 2 (`S2-01`) |
