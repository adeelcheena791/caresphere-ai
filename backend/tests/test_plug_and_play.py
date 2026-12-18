"""Plug-and-play: adding keys later must work with zero code change.
All network mocked. Covers LLM cited/uncited/timeout, USDA, Google Maps."""
import asyncio
import httpx
import pytest
from app import integrations
from app.config import settings
from app.rag import llm
from app.rag.evidence import validate_answer

PASSAGES = [{"text": "Diabetes is a disease in which blood glucose levels are too high."}]


def _mock_transport(handler):
    return httpx.MockTransport(handler)


def test_llm_cited_answer_accepted(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "test-key")
    monkeypatch.setattr(settings, "openrouter_api_key", "")

    def handler(request):
        return httpx.Response(200, json={"choices": [{"message": {
            "content": "Diabetes means blood glucose is too high [1]."}}]})

    orig = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient",
                        lambda **kw: orig(transport=_mock_transport(handler), **{
                            k: v for k, v in kw.items() if k != "transport"}))
    answer, provider = asyncio.run(llm.generate("What is diabetes?", PASSAGES))
    assert provider == "groq"
    assert validate_answer(answer, PASSAGES)["ok"] is True


def test_llm_uncited_answer_rejected_by_validation():
    check = validate_answer("Diabetes is cured by this secret herb, trust me.", PASSAGES)
    assert check["ok"] is False


def test_llm_timeout_falls_back(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "test-key")
    monkeypatch.setattr(settings, "openrouter_api_key", "")

    def handler(request):
        raise httpx.ReadTimeout("slow", request=request)

    orig = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient",
                        lambda **kw: orig(transport=_mock_transport(handler), **{
                            k: v for k, v in kw.items() if k != "transport"}))
    answer, provider = asyncio.run(llm.generate("What is diabetes?", PASSAGES))
    assert answer is None and provider == "retrieval_only"


def test_llm_no_key_book_mode(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "")
    monkeypatch.setattr(settings, "openrouter_api_key", "")
    answer, provider = asyncio.run(llm.generate("What is diabetes?", PASSAGES))
    assert answer is None and provider == "retrieval_only"


def test_usda_key_switches_on(monkeypatch):
    monkeypatch.setattr(settings, "usda_api_key", "")
    assert asyncio.run(integrations.usda_food("banana")) == []

    async def fake_get_json(url, params=None, cache_key=""):
        assert params["api_key"] == "test-usda-key"
        return {"foods": [{"description": "BANANA, RAW", "fdcId": 1, "foodNutrients": [
            {"nutrientName": "Energy", "value": 89, "unitName": "KCAL"}]}]}

    monkeypatch.setattr(settings, "usda_api_key", "test-usda-key")
    monkeypatch.setattr(integrations, "_get_json", fake_get_json)
    result = asyncio.run(integrations.usda_food("banana"))
    assert result and result[0]["nutrients"]["Energy"] == "89 KCAL"


def test_google_key_switches_on(monkeypatch):
    monkeypatch.setattr(settings, "google_maps_api_key", "")
    assert asyncio.run(integrations.google_nearby("pharmacy", 31.5, 74.3)) == []

    async def fake_get_json(url, params=None, cache_key=""):
        assert params["key"] == "test-google-key"
        return {"results": [{"name": "Test Pharmacy", "vicinity": "Main Road",
                              "geometry": {"location": {"lat": 31.51, "lng": 74.31}}}]}

    monkeypatch.setattr(settings, "google_maps_api_key", "test-google-key")
    monkeypatch.setattr(integrations, "_get_json", fake_get_json)
    result = asyncio.run(integrations.google_nearby("pharmacy", 31.5, 74.3))
    assert result and result[0]["name"] == "Test Pharmacy"
    assert result[0]["distance_km"] > 0


def test_medlineplus_xml_parse():
    xml = """<nlmSearchResult><list><document url="https://medlineplus.gov/diabetes.html">
    <content name="title">Diabetes</content>
    <content name="FullSummary">Blood glucose too high.</content>
    </document></list></nlmSearchResult>"""
    result = integrations.parse_medlineplus_xml(xml)
    assert result[0]["title"] == "Diabetes"
    assert "medlineplus.gov" in result[0]["url"]


def test_grok_key_works_with_no_code_change_and_falls_back(monkeypatch):
    """Grok (xAI) answers first when its key is set; a free service takes over if it fails."""
    monkeypatch.setattr(settings, "xai_api_key", "test-key")
    monkeypatch.setattr(settings, "groq_api_key", "free-key")
    monkeypatch.setattr(settings, "llm_provider_chain", "xai,groq")
    assert llm.active_providers()[:2] == ["xai", "groq"]
    seen = []

    def handler(request):
        seen.append((request.url.host, request.headers["authorization"], request.read()))
        if request.url.host == "api.x.ai":
            return httpx.Response(429, json={})
        return httpx.Response(200, json={"choices": [{"message": {"content": "Diabetes means high blood glucose [1]."}}]})

    orig = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient",
                        lambda **kw: orig(transport=_mock_transport(handler), **{
                            k: v for k, v in kw.items() if k != "transport"}))
    llm._answers.clear()
    answer, provider = asyncio.run(llm.generate("What is diabetes?", PASSAGES))
    assert provider == "groq" and answer
    assert seen[0][0] == "api.x.ai" and seen[0][1] == "Bearer test-key"
    assert b"grok-4.20-0309-non-reasoning" in seen[0][2]
