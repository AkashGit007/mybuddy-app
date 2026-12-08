import json

import pytest

from app.research.providers import (
    FakeResearchProvider,
    ResearchConfigError,
    ResearchError,
    ResearchSettings,
    build_provider,
    enforce_real_sources,
    parse_findings,
)
from app.research.schemas import ResearchFindings


def valid_data():
    return {
        "summary": "Short summary.",
        "trends": [
            {"title": "Trend A", "detail": "Detail A", "source_ids": ["s1"]},
            {"title": "Trend B", "detail": "Detail B", "source_ids": ["s2"]},
        ],
        "competitors": [{"title": "Rival", "detail": "Detail", "source_ids": ["s1", "s2"]}],
        "price_bands": [],
        "risks": [],
        "sources": [
            {"id": "s1", "title": "One", "url": "https://example.com/one"},
            {"id": "s2", "title": "Two", "url": "https://example.org/two/"},
        ],
    }


def test_valid_findings_pass():
    assert ResearchFindings.model_validate(valid_data()).trends[0].title == "Trend A"


def test_unknown_source_id_rejected():
    data = valid_data()
    data["trends"][0]["source_ids"] = ["s9"]
    with pytest.raises(ValueError):
        ResearchFindings.model_validate(data)


def test_duplicate_source_ids_rejected():
    data = valid_data()
    data["sources"][1]["id"] = "s1"
    with pytest.raises(ValueError):
        ResearchFindings.model_validate(data)


def test_finding_without_source_rejected():
    data = valid_data()
    data["trends"][0]["source_ids"] = []
    with pytest.raises(ValueError):
        ResearchFindings.model_validate(data)


@pytest.mark.parametrize("url", ["javascript:alert(1)", "ftp://example.com/x", "example.com", "http://a b"])
def test_non_web_urls_rejected(url):
    data = valid_data()
    data["sources"][0]["url"] = url
    with pytest.raises(ValueError):
        ResearchFindings.model_validate(data)


def test_at_least_one_trend_and_one_source_required():
    data = valid_data()
    data["trends"] = []
    with pytest.raises(ValueError):
        ResearchFindings.model_validate(data)


def test_enforce_real_sources_keeps_only_seen_urls():
    findings = ResearchFindings.model_validate(valid_data())
    cleaned = enforce_real_sources(findings, ["https://example.com/one"])
    assert [s.id for s in cleaned.sources] == ["s1"]
    assert [t.title for t in cleaned.trends] == ["Trend A"]
    assert cleaned.competitors[0].source_ids == ["s1"]


def test_enforce_real_sources_ignores_trailing_slash_and_case():
    findings = ResearchFindings.model_validate(valid_data())
    cleaned = enforce_real_sources(findings, ["HTTPS://EXAMPLE.ORG/two", "https://example.com/one/"])
    assert {s.id for s in cleaned.sources} == {"s1", "s2"}


def test_enforce_real_sources_fails_when_nothing_is_backed():
    findings = ResearchFindings.model_validate(valid_data())
    with pytest.raises(ResearchError):
        enforce_real_sources(findings, ["https://never-searched.example/x"])


def test_parse_findings_handles_fences_and_prose():
    text = "Here you go:\n```json\n" + json.dumps(valid_data()) + "\n```\nHope that helps."
    result = parse_findings(text, ["https://example.com/one", "https://example.org/two"])
    assert len(result.sources) == 2


@pytest.mark.parametrize("text", ["no json here", "{not valid json}", "{}", '{"summary": "x"}'])
def test_parse_findings_rejects_bad_output(text):
    with pytest.raises(ResearchError):
        parse_findings(text, ["https://example.com/one"])


def test_fake_provider_output_is_valid_and_labelled():
    findings = FakeResearchProvider().research({"product_category": "ethnic_wear", "audience_region": "Pune"})
    assert findings.summary.startswith("SAMPLE DATA")
    ResearchFindings.model_validate(findings.model_dump())


def test_build_provider_requires_a_key():
    with pytest.raises(ResearchConfigError):
        build_provider(ResearchSettings(_env_file=None, research_provider="anthropic", anthropic_api_key=None))


def test_build_provider_rejects_unknown_name():
    with pytest.raises(ResearchConfigError):
        build_provider(ResearchSettings(_env_file=None, research_provider="mystery"))


def test_build_provider_fake_and_anthropic():
    assert build_provider(ResearchSettings(_env_file=None, research_provider="fake")).model_name == "fake"
    real = build_provider(
        ResearchSettings(_env_file=None, research_provider="anthropic", anthropic_api_key="sk-test-123")
    )
    assert real.model_name
