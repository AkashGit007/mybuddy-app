# 0004: Brand brief intake before any AI step

Status: accepted

## Context
Later steps (research, design, costing, sourcing) need structured facts about the
brand. Free-text prompts would make results hard to check and hard to test.

## Decision
- Each brand has at most one brief, stored in `brand_briefs` (unique `brand_id`),
  saved with `PUT /workspaces/{ws}/brands/{id}/brief` (create or update) and read with `GET`.
- The brief is a fixed set of choices plus a few bounded text fields. Allowed values live
  in the Pydantic schema (`BriefIn`) and are mirrored in the frontend (`src/lib/brief.ts`).
  The server is the authority; the browser check only saves a round trip.
- Money is stored as integer minor units (`budget_minor`) and converted with `Decimal`
  in `app/money.py`. No floats anywhere in the path. The API returns the amount as a
  string such as `"1500000.00"`.
- `brand_briefs` carries `workspace_id` like every workspace-scoped table. Routes go
  through `get_brand`, so a brand from another workspace is a 404, not a 403.
- No LLM is involved in intake.

## Consequences
- Every later step can rely on validated fields instead of parsing prose.
- Adding an option (for example a new product category) means changing the schema, the
  frontend list and the tests together.
- A model change needs a new Alembic migration; `test_migration_matches_models` fails otherwise.
