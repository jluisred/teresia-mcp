import urllib.parse
from teresia_mcp.api_client import client


def _encode(concept_id: str) -> str:
    return urllib.parse.quote(concept_id, safe="")


def _fmt_mapping(m: dict) -> str:
    classes = m.get("classes", [])
    relation = m.get("process", {}).get("relation", "mapped-to")
    relation_short = relation.split("#")[-1] if "#" in relation else relation.split("/")[-1]
    parts = [f"{c.get('ontology', '?')}:{c.get('@id', '?').split('/')[-1]}" for c in classes]
    return f"  {f' <-[{relation_short}]-> '.join(parts)}"


async def get_concept_mappings(ontology: str, concept_id: str, limit: int = 50) -> str:
    """Get all external mappings for a concept (cross-ontology equivalences)."""
    items = await client.get_all(
        f"/ontologies/{ontology}/classes/{_encode(concept_id)}/mappings",
        max_items=limit
    )
    if not items:
        return f"No mappings found for {concept_id}."
    lines = [_fmt_mapping(m) for m in items]
    return f"Mappings for {concept_id} ({len(lines)} found):\n" + "\n".join(lines)


async def find_cross_ontology_mappings(ontology_a: str, ontology_b: str | None = None, limit: int = 50) -> str:
    """Find mappings between two ontologies, or all mappings for one ontology."""
    params = {"ontologies": f"{ontology_a},{ontology_b}" if ontology_b else ontology_a}
    items = await client.get_all("/mappings", max_items=limit, params=params)
    if not items:
        return "No cross-ontology mappings found."
    lines = [_fmt_mapping(m) for m in items]
    header = f"Cross-ontology mappings ({ontology_a} ↔ {ontology_b or 'all'}) — {len(lines)} found:"
    return header + "\n" + "\n".join(lines)


TOOLS = [get_concept_mappings, find_cross_ontology_mappings]
