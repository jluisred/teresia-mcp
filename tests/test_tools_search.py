import pytest
import respx
import httpx
import json
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"
SEARCH_RESULTS = json.loads((FIXTURES / "search_results.json").read_text())
ANNOTATIONS = json.loads((FIXTURES / "annotations.json").read_text())


@respx.mock
@pytest.mark.asyncio
async def test_search_terms_returns_results():
    from teresia_mcp.tools.search import search_terms
    respx.get("http://test-api:9393/search").mock(return_value=httpx.Response(200, json=SEARCH_RESULTS))
    result = await search_terms(query="diabetes", ontologies=["SNOMEDCT"])
    assert "Diabetes mellitus" in result
    assert "SNOMEDCT" in result


@respx.mock
@pytest.mark.asyncio
async def test_search_terms_no_ontology_filter():
    from teresia_mcp.tools.search import search_terms
    respx.get("http://test-api:9393/search").mock(return_value=httpx.Response(200, json=SEARCH_RESULTS))
    result = await search_terms(query="diabetes")
    assert "Diabetes mellitus" in result


@respx.mock
@pytest.mark.asyncio
async def test_smart_search_passthrough_when_llm_disabled():
    # LLM_ENABLED=false in test env — preprocess_search returns query as-is
    from teresia_mcp.tools.search import smart_search
    respx.get("http://test-api:9393/search").mock(return_value=httpx.Response(200, json=SEARCH_RESULTS))
    result = await smart_search(text="diabetes", ontologies=["SNOMEDCT"])
    assert "Diabetes mellitus" in result


@respx.mock
@pytest.mark.asyncio
async def test_annotate_text():
    from teresia_mcp.tools.search import annotate_text
    payload = {"annotations": ANNOTATIONS, "hierarchy": []}
    respx.post("http://test-api:9393/annotator").mock(return_value=httpx.Response(200, json=payload))
    result = await annotate_text(text="Patient has diabetes")
    assert result
