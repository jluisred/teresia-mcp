import pytest
import respx
import httpx
import json
import urllib.parse
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"
CONCEPT = json.loads((FIXTURES / "concept.json").read_text())
CONCEPT_ID = "http://purl.bioontology.org/ontology/SNOMEDCT/73211009"


@respx.mock
@pytest.mark.asyncio
async def test_get_concept():
    from teresia_mcp.tools.concepts import get_concept
    encoded = urllib.parse.quote(CONCEPT_ID, safe="")
    respx.get(f"http://test-api:9393/ontologies/SNOMEDCT/classes/{encoded}").mock(
        return_value=httpx.Response(200, json=CONCEPT)
    )
    result = await get_concept(ontology="SNOMEDCT", concept_id=CONCEPT_ID)
    assert "Diabetes mellitus" in result


@respx.mock
@pytest.mark.asyncio
async def test_get_root_concepts():
    from teresia_mcp.tools.concepts import get_root_concepts
    roots = {"collection": [CONCEPT], "totalCount": 1, "page": 1, "pageSize": 50}
    respx.get("http://test-api:9393/ontologies/SNOMEDCT/classes/roots").mock(
        return_value=httpx.Response(200, json=roots)
    )
    result = await get_root_concepts(ontology="SNOMEDCT")
    assert "Diabetes mellitus" in result


@respx.mock
@pytest.mark.asyncio
async def test_navigate_hierarchy_children():
    from teresia_mcp.tools.concepts import navigate_hierarchy
    encoded = urllib.parse.quote(CONCEPT_ID, safe="")
    children = {"collection": [{"prefLabel": "Type 1 diabetes", "@id": "http://ex.org/1"}], "totalCount": 1}
    respx.get(f"http://test-api:9393/ontologies/SNOMEDCT/classes/{encoded}/children").mock(
        return_value=httpx.Response(200, json=children)
    )
    result = await navigate_hierarchy(ontology="SNOMEDCT", concept_id=CONCEPT_ID, direction="children")
    assert "Type 1 diabetes" in result
