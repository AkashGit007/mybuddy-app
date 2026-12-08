# Project Status

## Current Phase
Phase 5: Research step (written, not yet run). Phase 4 backend tests passed (47 total) before Phase 5 was added.

## Completed and verified
- Phase 1: `pytest` passed; `uvicorn` served `/health` and `/docs`; frontend dev server started.
- Phases 2 to 4 backend: `pytest` passed (47 tests) and `alembic upgrade head` ran on SQLite.
- Signup page loads in the browser and reaches the backend.

## Written but NOT YET TESTED
- Phase 4 additions: `PUT` in CORS, `app/money.py` tests, migration `0002` downgrade test, `BriefForm.tsx` and `lib/brief.ts` in the browser.
- Phase 5 backend: `research_runs` table and migration `0003`; `POST`/`GET /workspaces/{id}/brands/{brand_id}/research`;
  provider layer (`fake` and `anthropic`); tests in `test_research.py` and `test_research_schemas.py`.
- Phase 5 frontend: `ResearchPanel.tsx` and `lib/research.ts`, shown under the brief once it is saved.

## To verify
1. `cd backend && pytest` passes.
2. `alembic upgrade head` applies `0002` and `0003`.
3. `cd frontend && npm run build && npm run lint` pass.
4. Browser: save a brief, click "Run research", see sample data (with `RESEARCH_PROVIDER=fake`).
5. With a real key: `RESEARCH_PROVIDER=anthropic`, run research, check that each source link opens.

## Known Issues
- No frontend tests yet.
- Token is kept in `localStorage` (decision 0003).
- Real research needs `ANTHROPIC_API_KEY`; the Anthropic code path has not been run against the live API.

## Next Task
Pick the next module after research (design/costing/sourcing), then frontend tests (Vitest, Playwright).

## Phase 6: Unit costing (8 December 2026)
- Added `app/costing.py`, `routers/costing.py`, migration `0004`, `test_costing.py`, `CostPanel.tsx`.
- Decision: only inputs are stored; results are recalculated by plain code (no LLM). One sheet per brand.
- Backend: 95 tests passed in a sandbox using stand-ins for `config.py`, `security.py`, `routers/auth.py`, `alembic.ini`, `env.py`. NOT yet run on the real project.
- Frontend: not built, linted or tried in a browser.

## Phase 7: Supplier quotes (8 December 2026)
- Founder-entered quotes (add, list, delete, use in costing). Migration `0005`. CORS now allows DELETE.
- Backend tested in the sandbox with stand-ins for missing files; NOT yet run on the real project. Frontend type-checked only.

## Phase 8: Launch checklist (8 December 2026)
- Automatic items from saved data plus manual ticks. Migration `0006`.
- Sandbox tests only (stand-ins for missing files). Frontend type-checked only.
- Owner reported Phase 7 "done"; test output not shared.

## Phase 9: Design specification and first frontend tests
- Founder-written spec with text download. Migration `0007`. Checklist includes it. Vitest tests for the API client.
- Verified in a sandbox on a copy of the real source; build used stand-in fonts. Not yet tried in a browser.

## Phase 10: Stage tabs, login lockout, CI
- Five wrong passwords locks that email and address for 15 minutes (in memory, single process).
- GitHub Actions workflow added; it has not run yet. Tabs not yet tried in a browser.
