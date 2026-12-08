# 0001: Modular monolith with separate frontend and backend

Status: accepted

## Context
The product starts with fashion and apparel and must extend to other consumer
categories. The team is small and the domain is still being discovered.

## Decision
- One FastAPI backend (modular monolith) in `backend/`, organised by domain
  modules as they appear (auth, workspaces, research, costing, sourcing).
- One Next.js frontend in `frontend/`.
- PostgreSQL for data, Redis for background jobs, all run locally via Docker Compose.
- The frontend talks to the backend only over HTTP. Configuration and secrets
  come from environment variables.

## Consequences
- Simple to run and test as one unit; modules can be split into services later
  if a clear need appears.
- Industry-specific logic (fashion first) lives in modules, not in the core,
  so other industries can be added without rewrites.
