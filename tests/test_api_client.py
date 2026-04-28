import pytest
import respx
import httpx
import json
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def ontology_fixture():
    return json.loads((FIXTURES / "ontology.json").read_text())


@respx.mock
@pytest.mark.asyncio
async def test_get_returns_json(ontology_fixture):
    from teresia_mcp.api_client import TeresiaClient
    respx.get("http://test-api:9393/ontologies/SNOMED").mock(
        return_value=httpx.Response(200, json=ontology_fixture)
    )
    client = TeresiaClient()
    result = await client.get("/ontologies/SNOMED")
    assert result["acronym"] == "SNOMED"
    await client.close()


@respx.mock
@pytest.mark.asyncio
async def test_get_all_paginates():
    from teresia_mcp.api_client import TeresiaClient
    page1 = {"collection": [{"id": 1}, {"id": 2}], "totalCount": 4, "page": 1, "pageSize": 2}
    page2 = {"collection": [{"id": 3}, {"id": 4}], "totalCount": 4, "page": 2, "pageSize": 2}
    respx.get("http://test-api:9393/ontologies").mock(side_effect=[
        httpx.Response(200, json=page1),
        httpx.Response(200, json=page2),
    ])
    client = TeresiaClient()
    result = await client.get_all("/ontologies", max_items=10)
    assert len(result) == 4
    assert result[2]["id"] == 3
    await client.close()


@respx.mock
@pytest.mark.asyncio
async def test_get_all_respects_max_items():
    from teresia_mcp.api_client import TeresiaClient
    page = {"collection": [{"id": i} for i in range(50)], "totalCount": 200, "page": 1, "pageSize": 50}
    respx.get("http://test-api:9393/ontologies").mock(return_value=httpx.Response(200, json=page))
    client = TeresiaClient()
    result = await client.get_all("/ontologies", max_items=10)
    assert len(result) == 10
    await client.close()
