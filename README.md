# AI Fashion Founder

An AI-powered platform to help people research, design, cost, source, and launch consumer product brands.

## Initial Focus
Fashion and apparel. Later: footwear, accessories, cosmetics, home decor and other consumer categories.

## Architecture
- Frontend: Next.js, React, TypeScript, Tailwind (`frontend/`)
- Backend: Python, FastAPI (`backend/`)
- Database: PostgreSQL. Background jobs: Redis. AI orchestration: LangGraph (later phases)
- Deployment: Docker

Decisions are recorded in `docs/decisions/`.

## Run locally
```bash
cp .env.example .env            # set a real POSTGRES_PASSWORD
docker compose up --build       # postgres, redis, backend on :8000

cd frontend
cp .env.example .env.local
npm install
npm run dev                     # http://localhost:3000
```

## Test
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

## Development Status
See `PROJECT_STATUS.md`.
