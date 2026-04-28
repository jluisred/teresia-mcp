import pytest
import respx
import httpx

REPORT = {
    "SNOMED": {"parseTime": "2026-04-01", "submissionStatus": "RDF_DONE", "classCount": 350000},
    "ICD10": {"parseTime": "2026-03-15", "submissionStatus": "RDF_DONE", "classCount": 72000},
}


@respx.mock
@pytest.mark.asyncio
async def test_get_ontologies_report():
    from teresia_mcp.tools.admin import get_ontologies_report
    respx.get("http://test-api:9393/admin/ontologies_report").mock(
        return_value=httpx.Response(200, json=REPORT)
    )
    result = await get_ontologies_report()
    assert "SNOMED" in result
    assert "RDF_DONE" in result


@respx.mock
@pytest.mark.asyncio
async def test_trigger_parsing():
    from teresia_mcp.tools.admin import trigger_parsing
    respx.put("http://test-api:9393/admin/ontologies/SNOMED").mock(
        return_value=httpx.Response(200, json={"queued": True})
    )
    result = await trigger_parsing(acronym="SNOMED", actions=["parse"])
    assert "queued" in result.lower() or "SNOMED" in result
