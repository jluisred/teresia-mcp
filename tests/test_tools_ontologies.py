import pytest
import respx
import httpx

ONTOLOGIES_LIST = {
    "collection": [
        {"acronym": "SNOMED", "name": "SNOMED CT", "metrics": {"classes": 350000}},
        {"acronym": "ICD10", "name": "ICD-10", "metrics": {"classes": 72000}},
    ],
    "totalCount": 2, "page": 1, "pageSize": 50,
}
ONTOLOGY_DETAIL = {
    "acronym": "SNOMED", "name": "SNOMED CT",
    "latestSubmission": {"version": "2024-01", "status": "parsed"},
}


@respx.mock
@pytest.mark.asyncio
async def test_browse_ontologies_returns_list():
    from teresia_mcp.tools.ontologies import browse_ontologies
    respx.get("http://test-api:9393/ontologies").mock(return_value=httpx.Response(200, json=ONTOLOGIES_LIST))
    result = await browse_ontologies(limit=10)
    assert "SNOMED" in result
    assert "ICD10" in result


@respx.mock
@pytest.mark.asyncio
async def test_get_ontology_returns_details():
    from teresia_mcp.tools.ontologies import get_ontology
    respx.get("http://test-api:9393/ontologies/SNOMED").mock(return_value=httpx.Response(200, json=ONTOLOGY_DETAIL))
    result = await get_ontology(acronym="SNOMED")
    assert "SNOMED CT" in result
    assert "2024-01" in result


@respx.mock
@pytest.mark.asyncio
async def test_download_ontology_info():
    from teresia_mcp.tools.ontologies import download_ontology_info
    payload = {"@id": "http://test-api:9393/ontologies/SNOMED/download", "links": {"download": "http://test-api:9393/ontologies/SNOMED/download"}}
    respx.get("http://test-api:9393/ontologies/SNOMED/download").mock(return_value=httpx.Response(200, json=payload))
    result = await download_ontology_info(acronym="SNOMED")
    assert "download" in result.lower()
