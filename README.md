# Sales Insight Automator

> **Rabbitt AI** · AI Cloud DevOps Sprint Project  
> Upload sales data → AI analysis → executive brief in your inbox.

![CI](https://github.com/your-org/sales-insight-automator/actions/workflows/ci.yml/badge.svg)

---

## Architecture Overview

```
┌─────────────────────┐        ┌──────────────────────────────┐
│   React Frontend    │──────▶│   FastAPI Backend             │
│   (Vite + Nginx)    │  HTTP  │                              │
│   Vercel / Docker   │        │  ┌──────────┐  ┌──────────┐ │
└─────────────────────┘        │  │ File     │  │ AI       │ │
                               │  │ Parser   │  │ Service  │ │
                               │  │ (pandas) │  │(Gemini/  │ │
                               │  └──────────┘  │ Groq)    │ │
                               │                └──────────┘ │
                               │  ┌──────────┐               │
                               │  │ Email    │               │
                               │  │ Service  │               │
                               │  │ (SMTP)   │               │
                               │  └──────────┘               │
                               └──────────────────────────────┘
```

**Stack:**  
- **Frontend:** React 18 + Vite · deployed on Vercel  
- **Backend:** FastAPI (Python 3.12) · deployed on Render  
- **AI:** Google Gemini 1.5 Flash (or Groq Llama3)  
- **Email:** SMTP (Gmail App Passwords)  
- **Container:** Docker multi-stage builds + Nginx  
- **CI/CD:** GitHub Actions

---

## Quick Start (Docker)

### Prerequisites
- Docker 24+ and Docker Compose v2
- A `.env` file (see below)

### 1. Clone & Configure

```bash
git clone https://github.com/your-org/sales-insight-automator.git
cd sales-insight-automator

# Copy and fill in your secrets
cp .env.example .env
nano .env
```

### 2. Start the full stack

```bash
docker compose up --build
```

| Service  | URL                          |
|----------|------------------------------|
| Frontend | http://localhost:3000        |
| API      | http://localhost:8000        |
| Swagger  | http://localhost:8000/docs   |
| ReDoc    | http://localhost:8000/redoc  |

### 3. Stop

```bash
docker compose down
```

---

## Local Development (without Docker)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp ../.env.example .env
# edit .env with your keys

uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install

# Point to local backend
echo "VITE_API_URL=http://localhost:8000" > .env.local

npm run dev   # → http://localhost:5173
```

---

## Environment Variables

Copy `.env.example` → `.env` and fill in:

| Variable              | Required | Description                                   |
|-----------------------|----------|-----------------------------------------------|
| `GEMINI_API_KEY`      | ✅       | Google AI Studio key                          |
| `GROQ_API_KEY`        | ⚠️       | Alternative if `AI_PROVIDER=groq`             |
| `AI_PROVIDER`         | ✅       | `gemini` or `groq`                            |
| `SMTP_USER`           | ✅       | Gmail address for sending                     |
| `SMTP_PASSWORD`       | ✅       | Gmail App Password (not account password)     |
| `EMAIL_FROM_ADDRESS`  | ✅       | From address (usually same as SMTP_USER)      |
| `API_KEY`             | ❌       | Optional bearer token to protect `/analyze`   |
| `ALLOWED_ORIGINS`     | ✅       | JSON array of frontend origins                |
| `SECRET_KEY`          | ✅       | Random hex string (`openssl rand -hex 32`)    |

---

## Security

### Endpoint Protection

The API uses a layered security approach:

1. **API Key Authentication** (`X-API-Key` header)  
   Set `API_KEY` in `.env`. When set, all `POST /api/v1/analyze` requests must include the matching header. If `API_KEY` is empty, the guard is disabled (useful for local dev).

2. **Rate Limiting** (SlowAPI)  
   `10 requests / minute` per IP on the analyze endpoint. Configurable via `RATE_LIMIT_ANALYZE`.

3. **File Validation**  
   - Extension allowlist: `.csv`, `.xlsx`, `.xls` only  
   - Size cap: 10 MB max (configurable)  
   - Content parsed and validated before AI processing

4. **CORS**  
   Strict origin allowlist via `ALLOWED_ORIGINS`. Defaults deny all cross-origin requests not explicitly listed.

5. **Trusted Hosts** (production)  
   `TrustedHostMiddleware` active when `ENVIRONMENT=production`.

6. **Non-root Docker container**  
   Backend runs as `appuser` (non-root) inside the container.

7. **Nginx Security Headers** (frontend)  
   `X-Frame-Options`, `X-Content-Type-Options`, `Content-Security-Policy`, `Referrer-Policy`, and `Permissions-Policy` set on all responses.

---

## Deployment

### Backend → Render

1. Push to GitHub.
2. In [Render](https://render.com), create a **Web Service** from your repo.
3. Set **Root Directory** to `backend`.
4. Set **Build Command**: `pip install -r requirements.txt`
5. Set **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. Add all environment variables from `.env.example` in the Render dashboard.

### Frontend → Vercel

1. In [Vercel](https://vercel.com), import your GitHub repo.
2. Set **Root Directory** to `frontend`.
3. Set **Environment Variable**: `VITE_API_URL=https://your-backend.render.com`
4. Deploy.

---

## API Reference

Interactive docs available at `/docs` (Swagger UI) and `/redoc` (ReDoc).

### `POST /api/v1/analyze`

**Request** (`multipart/form-data`):

| Field            | Type   | Description                        |
|------------------|--------|------------------------------------|
| `file`           | File   | `.csv`, `.xlsx`, or `.xls` ≤ 10 MB |
| `recipient_email`| string | Delivery email address             |

**Headers** (optional):
```
X-API-Key: your-api-key
```

**Success Response** (`200`):
```json
{
  "status": "success",
  "message": "Summary generated and delivered successfully.",
  "recipient": "exec@company.com",
  "filename": "sales_q1_2026.csv",
  "rows_processed": 6,
  "summary_preview": "## Executive Summary\n..."
}
```

**Error Responses:**
| Code | Meaning                          |
|------|----------------------------------|
| 400  | Invalid file type                |
| 401  | Missing/invalid API key          |
| 413  | File exceeds 10 MB limit         |
| 422  | File contains no parseable data  |
| 429  | Rate limit exceeded              |
| 502  | Upstream AI or email error       |

---

## CI/CD Pipeline

GitHub Actions runs on every **Pull Request to `main`**:

| Job               | What it does                                      |
|-------------------|---------------------------------------------------|
| `backend`         | Ruff lint + format check + pytest                 |
| `backend-docker`  | Multi-stage Docker build (validates Dockerfile)   |
| `frontend`        | ESLint + Vite production build                    |
| `frontend-docker` | Nginx Docker build                                |

All jobs must pass before merging.

---

## Project Structure

```
sales-insight-automator/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, middleware
│   │   ├── config.py          # Pydantic settings
│   │   ├── routers/
│   │   │   └── analyze.py     # POST /api/v1/analyze
│   │   ├── services/
│   │   │   ├── ai_service.py  # Gemini / Groq integration
│   │   │   ├── email_service.py # SMTP email delivery
│   │   │   └── file_parser.py # CSV/Excel → stats dict
│   │   └── middleware/
│   │       └── security.py    # API key auth dependency
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx            # Main UI component
│   │   ├── App.css            # Design system + styles
│   │   └── main.jsx           # React entry point
│   ├── Dockerfile             # Multi-stage Nginx build
│   ├── nginx.conf             # SPA routing + security headers
│   └── package.json
├── .github/
│   └── workflows/
│       └── ci.yml             # GitHub Actions CI
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Gmail App Password Setup

1. Enable 2FA on your Google Account.
2. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords).
3. Create an App Password for "Mail".
4. Use that 16-character password as `SMTP_PASSWORD`.

---

## License

Proprietary · © 2026 Rabbitt AI
