# LinguaOS ESP32-S3 Firmware PoC (Tuần 1–3)

## Cấu hình phần cứng mục tiêu
- **MCU:** `ESP32-S3R8` (512KB Internal SRAM, 8MB Octal PSRAM, 16MB Flash)
- **Audio Codec:** `ES7210` (2 mic MEMS + 1 kênh AEC reference loopback) + `ES8311` DAC
- **An toàn vật lý:** Công tắc gạt ngắt đường analog/nguồn mic kèm LED đỏ nối cứng phần cứng.

## Chiến lược PoC song song (ADR-0002)
1. `poc-webrtc/`: Chạy trực tiếp LiveKit ESP32 WebRTC SDK + `ESP-SR AFE` (AEC + NS + WakeNet9).
2. `poc-ws-opus/`: Truyền khung Opus 20ms qua 1 kết nối WebSocket/TLS lên `apps/audio-gateway`.

## Ngưỡng nghiệm thu bắt buộc sau 60 phút hội thoại liên tục
- `heap_caps_get_free_size(MALLOC_CAP_INTERNAL) >= 46080` (`45 KB`)
- `heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL) >= 24576` (`24 KB`)
- `heap_caps_get_free_size(MALLOC_CAP_SPIRAM) >= 1048576` (`1 MB`)
- CPU trung bình 2 core `< 70%`, mất gói `< 3%`, đánh thức nhầm `< 1 lần/giờ` @ 55 dB.
