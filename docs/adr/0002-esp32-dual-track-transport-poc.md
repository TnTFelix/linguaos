# ADR 0002: Đua song song giao thức thoại ESP32-S3 & Ngưỡng Internal SRAM

- **Trạng thái:** Đã chấp thuận (2026-11-29)
- **Tham chiếu:** Blueprint v2.2 §3.1

## Bối cảnh
Chip `ESP32-S3R8` có 8MB PSRAM nhưng chỉ có **512KB Internal SRAM** (nơi bắt buộc cấp phát DMA Wi-Fi/LWIP, ngữ cảnh TLS/DTLS và stack FreeRTOS). Khi bật đồng thời `ESP-SR AFE` (2-mic AEC + NS + WakeNet) và `Opus`, việc chạy toàn bộ stack WebRTC (ICE + DTLS-SRTP + SCTP) trực tiếp trên vi điều khiển có nguy cơ gây thiếu hoặc phân mảnh Internal SRAM.

## Quyết định
1. Chạy thử nghiệm song song từ Tuần 1 đến Tuần 3 giữa:
   - **Nhánh A1 (`webrtc`):** LiveKit ESP32 WebRTC SDK trực tiếp.
   - **Nhánh A2 (`ws_opus`):** Kết nối đơn WebSocket/TLS gửi khung Opus 20ms qua dịch vụ `apps/audio-gateway` chuyển tiếp vào LiveKit Room.
2. Đặt ngưỡng nghiệm thu cứng sau 60 phút hội thoại liên tục: `MALLOC_CAP_INTERNAL free ≥ 45KB` và `largest_free_block ≥ 24KB`, CPU `< 70%`, mất gói `< 3%`, đánh thức nhầm `< 1 lần/giờ` ở 55 dB.
