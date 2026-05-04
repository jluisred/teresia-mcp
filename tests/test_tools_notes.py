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
    # list_notes now uses /ontologies/:acronym/notes endpoint
    respx.get("http://test-api:9393/ontologies/SNOMED/notes").mock(
        return_value=httpx.Response(200, json=[NOTE])
    )
    result = await list_notes(ontology="SNOMED")
    assert "Missing synonym" in result


@respx.mock
@pytest.mark.asyncio
async def test_list_notes_empty():
    from teresia_mcp.tools.notes import list_notes
    respx.get("http://test-api:9393/ontologies/SNOMED/notes").mock(
        return_value=httpx.Response(200, json=[])
    )
    result = await list_notes(ontology="SNOMED")
    assert "No notes found" in result


@respx.mock
@pytest.mark.asyncio
async def test_create_note_success():
    from teresia_mcp.tools.notes import create_note
    respx.get("http://test-api:9393/ontologies/SNOMED").mock(
        return_value=httpx.Response(200, json={"@id": "http://api:9393/ontologies/SNOMED", "acronym": "SNOMED"})
    )
    respx.get("http://test-api:9393/users/admin").mock(
        return_value=httpx.Response(200, json={"@id": "http://api:9393/users/admin", "username": "admin"})
    )
    respx.post("http://test-api:9393/notes").mock(return_value=httpx.Response(201, json=NOTE))
    result = await create_note(ontology="SNOMED", subject="Missing synonym", body="Test body")
    assert "created" in result.lower() or "Missing synonym" in result


@respx.mock
@pytest.mark.asyncio
async def test_create_note_api_error():
    from teresia_mcp.tools.notes import create_note
    respx.get("http://test-api:9393/ontologies/SNOMED").mock(
        return_value=httpx.Response(200, json={"@id": "http://api:9393/ontologies/SNOMED", "acronym": "SNOMED"})
    )
    respx.get("http://test-api:9393/users/admin").mock(
        return_value=httpx.Response(200, json={"@id": "http://api:9393/users/admin", "username": "admin"})
    )
    respx.post("http://test-api:9393/notes").mock(
        return_value=httpx.Response(422, json={"errors": [{"creator": {"user": "not instance of user"}}]})
    )
    result = await create_note(ontology="SNOMED", subject="Test", body="Test")
    assert "422" in result or "validation error" in result.lower() or "conflict" in result.lower()
