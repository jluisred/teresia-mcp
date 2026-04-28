import json
from anthropic import AsyncAnthropic
from teresia_mcp.config import settings

_anthropic = AsyncAnthropic(api_key=settings.anthropic_api_key)
HAIKU = "claude-haiku-4-5-20251001"


async def preprocess_search(query: str, ontologies: list[str] | None) -> dict:
    if not settings.llm_enabled:
        return {"q": query, "ontologies": ontologies or [], "require_exact_match": False, "include_properties": False}
    prompt = (
        f'Convert this search request into TeresIA API parameters.\n'
        f'Query: "{query}"\n'
        f'Ontologies hint: {ontologies or "any"}\n\n'
        f'Return JSON only (no explanation):\n'
        f'{{"q": "core search term", "ontologies": ["ONT1"], "require_exact_match": false, "include_properties": false}}\n'
        f'Rules: q = core term(s) only; empty ontologies list = search all.'
    )
    msg = await _anthropic.messages.create(
        model=HAIKU, max_tokens=256,
        messages=[{"role": "user", "content": prompt}]
    )
    try:
        return json.loads(msg.content[0].text)
    except (json.JSONDecodeError, IndexError):
        return {"q": query, "ontologies": ontologies or [], "require_exact_match": False, "include_properties": False}


async def postprocess_annotations(raw: list | dict) -> str:
    if not settings.llm_enabled or not raw:
        return json.dumps(raw, indent=2)
    annotations = raw if isinstance(raw, list) else raw.get("collection", [])
    sample = annotations[:10]
    prompt = (
        f"Summarize these ontology text annotations as a markdown table.\n"
        f"Columns: | Matched Text | Concept Label | Ontology | Match Type |\n"
        f"Annotations JSON:\n{json.dumps(sample)}"
    )
    msg = await _anthropic.messages.create(
        model=HAIKU, max_tokens=512,
        messages=[{"role": "user", "content": prompt}]
    )
    return msg.content[0].text


async def summarize_tree(raw: dict) -> str:
    if not settings.llm_enabled or not raw:
        return json.dumps(raw, indent=2)
    prompt = (
        f"Render this ontology concept tree as an indented text outline.\n"
        f"Format each node as: <concept_id>: <prefLabel> (N children)\n"
        f"Tree JSON (truncated to 3000 chars):\n{json.dumps(raw)[:3000]}"
    )
    msg = await _anthropic.messages.create(
        model=HAIKU, max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )
    return msg.content[0].text
