# 0005: Research step with checked citations

Status: accepted

## Context
The research step is the first place an LLM touches the product. Its output must be
checkable, must not invent sources, and must not do financial arithmetic.

## Decision
- A research run reads the saved brief and produces `ResearchFindings`: a summary plus
  trends, competitors, price bands and risks. Every finding cites one or more source ids.
- The result is validated with Pydantic before it is stored. A finding that cites an unknown
  source, a source that is not an http(s) URL, or no source at all is rejected.
- With the Anthropic provider, a source is kept only if its URL appeared in a web search
  result during that run. Sources and findings that fail this are dropped; if nothing is
  left, the run fails with a clear message instead of showing unbacked claims.
- The model is told not to calculate money. Budget handling stays in `app/money.py`.
- Runs execute in a background task and are stored in `research_runs` (`running`,
  `succeeded`, `failed`). The UI polls the latest run. A run still `running` after
  10 minutes is marked failed so a crash never leaves a brand stuck.
- Providers are swappable behind `ResearchProvider`. `RESEARCH_PROVIDER=fake` returns
  clearly labelled sample data for development and tests; `anthropic` is the default.
- Unexpected errors are logged on the server; the user only sees a generic message.

## Consequences
- Tests never call a real LLM. A real run needs `ANTHROPIC_API_KEY` in `backend/.env`.
- Adding another provider means implementing one method and one branch in `build_provider`.
- Findings are only as good as the pages found; the summary should say when evidence is thin.
