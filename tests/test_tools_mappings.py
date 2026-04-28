import pytest
import respx
import httpx
import urllib.parse

CONCEPT_ID = "http://purl.bioontology.org/ontology/SNOMEDCT/73211009"
MAPPING = {
    "classes": [
        {"@id": CONCEPT_ID, "ontology": "SNOMEDCT"},
        {"@id": "http://purl.obolibrary.org/obo/DOID_9352", "ontology": "DOID"},
    ],
    "process": {"relation": "http://www.w3.org/2004/02/skos/core#exactMatch"},
}


@respx.mock
@pytest.mark.asyncio
async def test_get_concept_mappings():
    from teresia_mcp.tools.mappings import get_concept_mappings
    encoded = urllib.parse.quote(CONCEPT_ID, safe="")
    payload = {"collection": [MAPPING], "totalCount": 1}
    respx.get(f"http://test-api:9393/ontologies/SNOMEDCT/classes/{encoded}/mappings").mock(
        return_value=httpx.Response(200, json=payload)
    )
    result = await get_concept_mappings(ontology="SNOMEDCT", concept_id=CONCEPT_ID)
    assert "DOID" in result


@respx.mock
@pytest.mark.asyncio
async def test_find_cross_ontology_mappings():
    from teresia_mcp.tools.mappings import find_cross_ontology_mappings
    payload = {"collection": [MAPPING], "totalCount": 1}
    respx.get("http://test-api:9393/mappings").mock(return_value=httpx.Response(200, json=payload))
    result = await find_cross_ontology_mappings(ontology_a="SNOMEDCT", ontology_b="DOID")
    assert "SNOMEDCT" in result or "DOID" in result
