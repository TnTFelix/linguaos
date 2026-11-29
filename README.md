# LinguaOS Monorepo

> **Loa AI để bàn (OEM ESP32-S3) + Web App/PWA đa hồ sơ** — Từ học sinh lớp 3 đến người lớn đạt IELTS 8.0 tại Việt Nam.
> Tài liệu thiết kế chuẩn: [`docs/linguaos_master_blueprint_v2_2.md`](./docs/linguaos_master_blueprint_v2_2.md)

## Cấu trúc thư mục

```text
linguaos/
├─ apps/
│  ├─ api/            # FastAPI + SQLAlchemy 2.0 (asyncpg) + Alembic + ARQ + py-fsrs
│  ├─ web/            # Next.js (App Router) + TypeScript + Tailwind CSS + PWA
│  ├─ agent/          # LiveKit Agents (Python): Tutor / Fluency / Examiner State Machine
│  └─ audio-gateway/  # Dịch vụ cầu nối WS/TLS Opus <-> LiveKit Room (PoC Nhánh A2)
├─ packages/
│  └─ api-client/     # TypeScript SDK sinh từ OpenAPI schema của FastAPI
├─ firmware/          # Khung mã nguồn ESP-IDF (PoC WebRTC vs WS-Opus + AEC + WakeNet)
├─ infra/
│  ├─ docker-compose.yml
│  ├─ livekit.yaml
│  └─ scripts/init-db.sql
└─ docs/
   ├─ linguaos_master_blueprint_v2_2.md
   └─ adr/            # Architecture Decision Records
```

## Khởi chạy nhanh môi trường phát triển

### 1. Hạ tầng Docker (PostgreSQL 16, Redis 7, MinIO, LiveKit)
```powershell
cp .env.example .env
docker compose -f infra/docker-compose.yml up -d
```

### 2. Backend API & Database Migrations (`apps/api`)
```powershell
cd apps/api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# Chạy migration hai chiều kiểm chứng và khởi động API
alembic upgrade head
pytest -v
uvicorn app.main:app --reload --port 8000
```

### 3. Web App PWA (`apps/web`)
```powershell
cd apps/web
npm install
npm run dev
```
