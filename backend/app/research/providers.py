"""Research providers. The app only sees ResearchProvider.research(brief) -> ResearchFindings.

- FakeResearchProvider: clearly labelled sample data for development and tests.
- AnthropicResearchProvider: Claude with web search. Every source URL in the answer must
  have actually appeared in a search result, otherwise it is dropped (no invented citations).
"""

import json
from collections.abc import Iterable
from typing import Any, Protocol

from pydantic import SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.research.schemas import SECTIONS, Finding, ResearchFindings, Source


class ResearchError(Exception):
    """A research failure whose message is safe to show to the user."""


class ResearchConfigError(ResearchError):
    pass


class ResearchProvider(Protocol):
    model_name: str

    def research(self, brief: dict[str, Any]) -> ResearchFindings: ...


class ResearchSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    research_provider: str = "anthropic"  # anthropic | fake
    anthropic_api_key: SecretStr | None = None
    research_model: str = "claude-sonnet-5-5"
    research_max_searches: int = 5


# ---------------------------------------------------------------- parsing and checking


def _norm(url: str) -> str:
    return url.strip().rstrip("/").lower()


def extract_json(text: str) -> Any:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ResearchError("The model did not return structured findings")
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        raise ResearchError("The model returned findings that could not be read") from None


def enforce_real_sources(findings: ResearchFindings, allowed_urls: Iterable[str]) -> ResearchFindings:
    """Keep only sources that really appeared in search results, and only findings they back."""
    allowed = {_norm(u) for u in allowed_urls}
    data = findings.model_dump()
    kept = [s for s in data["sources"] if _norm(s["url"]) in allowed]
    kept_ids = {s["id"] for s in kept}

    for section in SECTIONS:
        cleaned = []
        for finding in data[section]:
            ids = [i for i in finding["source_ids"] if i in kept_ids]
            if ids:
                cleaned.append({**finding, "source_ids": ids})
        data[section] = cleaned

    used = {i for section in SECTIONS for f in data[section] for i in f["source_ids"]}
    data["sources"] = [s for s in kept if s["id"] in used]
    if not data["trends"] or not data["sources"]:
        raise ResearchError("The research did not include enough findings backed by real sources")
    return ResearchFindings.model_validate(data)


def parse_findings(text: str, allowed_urls: Iterable[str]) -> ResearchFindings:
    data = extract_json(text)
    try:
        findings = ResearchFindings.model_validate(data)
    except ValidationError:
        raise ResearchError("The model's findings did not match the required format") from None
    return enforce_real_sources(findings, allowed_urls)


# ---------------------------------------------------------------------------- providers


class FakeResearchProvider:
    """Deterministic sample data. Never mistake this for real research."""

    model_name = "fake"

    def research(self, brief: dict[str, Any]) -> ResearchFindings:
        category = str(brief.get("product_category", "product")).replace("_", " ")
        region = str(brief.get("audience_region", "your region"))
        cite = ["s1"]
        return ResearchFindings(
            summary=f"SAMPLE DATA, not real research. Placeholder findings for {category} in {region}.",
            trends=[Finding(title=f"Sample trend for {category}", detail="Placeholder trend.", source_ids=cite)],
            competitors=[Finding(title="Sample competitor", detail="Placeholder competitor.", source_ids=cite)],
            price_bands=[Finding(title="Sample price band", detail="Placeholder price band.", source_ids=cite)],
            risks=[Finding(title="Sample risk", detail="Placeholder risk.", source_ids=cite)],
            sources=[Source(id="s1", title="Sample source (not real research)", url="https://example.com/sample")],
        )


SYSTEM_PROMPT = """You are a market research analyst for new consumer product brands.
Use the web_search tool to research the brief you are given, then answer with ONE JSON object and nothing else.

Rules:
- Base every statement on pages you found with web_search. Do not invent facts, numbers or URLs.
- Do not do financial calculations or projections. Quote a figure only if a source states it, and attribute it.
- Every finding must cite one or more source ids. Each source must be a page that appeared in your search results.
- Be concrete and brief. If the evidence is thin, say so in the summary.

JSON shape:
{
  "summary": "string, max 2000 chars",
  "trends": [{"title": "string", "detail": "string", "source_ids": ["s1"]}],
  "competitors": [same shape],
  "price_bands": [same shape],
  "risks": [same shape],
  "sources": [{"id": "s1", "title": "page title", "url": "https://..."}]
}
Source ids are s1, s2, s3, ... Use at least one trend. Maximum 8 trends, 8 competitors, 6 price bands, 8 risks.
"""


def build_prompt(brief: dict[str, Any]) -> str:
    lines = [f"- {key}: {value}" for key, value in brief.items() if value not in (None, "", [])]
    return "Research this brand brief and return the JSON object.\n\n" + "\n".join(lines)


def _collect_urls(content: Iterable[Any]) -> list[str]:
    urls: list[str] = []
    for block in content:
        if getattr(block, "type", None) != "web_search_tool_result":
            continue
        results = getattr(block, "content", None)
        if isinstance(results, list):
            for result in results:
                url = getattr(result, "url", None)
                if isinstance(url, str):
                    urls.append(url)
    return urls


class AnthropicResearchProvider:
    def __init__(self, api_key: str, model: str, max_searches: int = 5) -> None:
        self._api_key = api_key
        self.model_name = model
        self._max_searches = max_searches

    def research(self, brief: dict[str, Any]) -> ResearchFindings:
        try:
            import anthropic
        except ImportError:
            raise ResearchConfigError("The 'anthropic' package is not installed") from None

        client = anthropic.Anthropic(api_key=self._api_key, timeout=180.0)
        messages: list[dict[str, Any]] = [{"role": "user", "content": build_prompt(brief)}]
        seen_urls: list[str] = []
        text = ""
        try:
            for _ in range(4):
                response = client.messages.create(
                    model=self.model_name,
                    max_tokens=6000,
                    system=SYSTEM_PROMPT,
                    tools=[
                        {
                            "type": "web_search_20250305",
                            "name": "web_search",
                            "max_uses": self._max_searches,
                        }
                    ],
                    messages=messages,
                )
                seen_urls.extend(_collect_urls(response.content))
                if response.stop_reason == "pause_turn":
                    messages.append({"role": "assistant", "content": response.content})
                    continue
                text = "".join(b.text for b in response.content if getattr(b, "type", None) == "text")
                break
            else:
                raise ResearchError("The research took too long. Please try again")
        except anthropic.AuthenticationError:
            raise ResearchConfigError("The Anthropic API key was rejected") from None
        except anthropic.RateLimitError:
            raise ResearchError("The AI service is busy. Please try again in a minute") from None
        except anthropic.APIError:
            raise ResearchError("The AI service returned an error. Please try again") from None

        return parse_findings(text, seen_urls)


def build_provider(settings: ResearchSettings | None = None) -> ResearchProvider:
    settings = settings or ResearchSettings()
    name = settings.research_provider.strip().lower()
    if name == "fake":
        return FakeResearchProvider()
    if name == "anthropic":
        key = settings.anthropic_api_key.get_secret_value().strip() if settings.anthropic_api_key else ""
        if not key:
            raise ResearchConfigError("ANTHROPIC_API_KEY is not set")
        return AnthropicResearchProvider(key, settings.research_model, settings.research_max_searches)
    raise ResearchConfigError("RESEARCH_PROVIDER must be 'anthropic' or 'fake'")
