import pytest
import respx
import httpx

NOTE = {
    "@id": "http://data.bioontology.org/notes/abc123",
    "subject": "Missing synonym",
    "body": "This concept is missing the Spanish synonym.",
    "creator": {"username": "joseluisr"},
    "created": "2026-04-01T10:00:00Z",
    "relatedOntology": "SNOMED",
}


@respx.mock
@pytest.mark.asyncio
async def test_list_notes_for_ontology():
    from teresia_mcp.tools.notes import list_notes
    payload = {"collection": [NOTE], "totalCount": 1}
    respx.get("http://test-api:9393/notes").mock(return_value=httpx.Response(200, json=payload))
    result = await list_notes(ontology="SNOMED")
    assert "Missing synonym" in result


@respx.mock
@pytest.mark.asyncio
async def test_create_note():
    from teresia_mcp.tools.notes import create_note
    respx.post("http://test-api:9393/notes").mock(return_value=httpx.Response(201, json=NOTE))
    result = await create_note(ontology="SNOMED", subject="Missing synonym", body="Test body")
    assert "created" in result.lower() or "Missing synonym" in result
