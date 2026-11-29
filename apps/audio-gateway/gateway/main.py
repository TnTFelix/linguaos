from fastapi import FastAPI, WebSocket, WebSocketDisconnect

app = FastAPI(title="LinguaOS ESP32-S3 WS-Opus Audio Gateway", version="0.1.0")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "transport": "ws_opus"}


@app.websocket("/ws/device/{device_id}")
async def device_opus_stream(websocket: WebSocket, device_id: str) -> None:
    """Receive 20ms Opus frames from ESP32-S3 over TLS WebSocket and bridge to LiveKit."""
    await websocket.accept()
    try:
        while True:
            _opus_frame = await websocket.receive_bytes()
            # Track A2 PoC (Week 1-3): forward Opus frame into LiveKit AudioSource
    except WebSocketDisconnect:
        return
