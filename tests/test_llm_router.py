import pytest
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.asyncio
async def test_preprocess_search_llm_disabled():
    from teresia_mcp.llm_router import preprocess_search
    result = await preprocess_search("diabetes", ["SNOMEDCT"])
    assert result["q"] == "diabetes"
    assert result["ontologies"] == ["SNOMEDCT"]


@pytest.mark.asyncio
async def test_postprocess_annotations_llm_disabled():
    from teresia_mcp.llm_router import postprocess_annotations
    annotations = json.loads((FIXTURES / "annotations.json").read_text())
    result = await postprocess_annotations(annotations)
    parsed = json.loads(result)
    assert parsed[0]["ontology"] == "SNOMEDCT"


@pytest.mark.asyncio
async def test_preprocess_search_llm_enabled():
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text='{"q": "diabetes mellitus", "ontologies": ["SNOMEDCT"], "require_exact_match": false, "include_properties": false}')]
    mock_client = MagicMock()
    mock_client.messages.create = AsyncMock(return_value=mock_response)

    with patch("teresia_mcp.llm_router.settings") as mock_settings, \
         patch("teresia_mcp.llm_router._anthropic", mock_client):
        mock_settings.llm_enabled = True
        from teresia_mcp import llm_router
        result = await llm_router.preprocess_search("find diabetes terms", ["SNOMEDCT"])

    assert result["q"] == "diabetes mellitus"
    assert "SNOMEDCT" in result["ontologies"]
