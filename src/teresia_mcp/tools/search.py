from teresia_mcp.api_client import client
from teresia_mcp.llm_router import preprocess_search, postprocess_annotations


async def search_terms(
    query: str,
    ontologies: list[str] | None = None,
    require_exact: bool = False,
    include_properties: bool = False,
    limit: int = 20,
) -> str:
    """Search for terms/concepts across ontologies. Supports natural language queries.

    Args:
        query: Search query (natural language or exact term)
        ontologies: Optional list of ontology acronyms to restrict search (e.g. ["SNOMEDCT", "ICD10"])
        require_exact: Only return exact label matches
        include_properties: Also search in property values
        limit: Max results to return (default 20)
    """
    params = await preprocess_search(query, ontologies)
    api_params: dict = {"q": params["q"], "pagesize": limit}
    if params.get("ontologies"):
        api_params["ontologies"] = ",".join(params["ontologies"])
    if params.get("require_exact_match") or require_exact:
        api_params["require_exact_match"] = "true"
    if params.get("include_properties") or include_properties:
        api_params["include_properties"] = "true"

    data = await client.get("/search", params=api_params)
    items = data.get("collection", []) if isinstance(data, dict) else []
    if not items:
        return f"No results found for '{query}'."
    lines = [
        f"- {r.get('prefLabel', '?')} [{r.get('ontologyAcronym', '?')}] — {r.get('@id', '?')}"
        for r in items[:limit]
    ]
    return f"Results for '{params['q']}' ({len(items)} found):\n" + "\n".join(lines)


async def annotate_text(
    text: str,
    ontologies: list[str] | None = None,
    semantic_types: list[str] | None = None,
    recognizer: str = "mgrep",
) -> str:
    """Annotate free text by finding matching ontology terms.

    Args:
        text: The text to annotate
        ontologies: Restrict to specific ontologies (acronyms)
        semantic_types: Filter by semantic type URIs
        recognizer: Annotation engine ('mgrep' default)
    """
    form_data: dict = {"text": text, "recognizer": recognizer}
    if ontologies:
        form_data["ontologies"] = ",".join(ontologies)
    if semantic_types:
        form_data["semantic_types"] = ",".join(semantic_types)

    data = await client.post("/annotator", data=form_data)
    annotations = data.get("annotations", data) if isinstance(data, dict) else data
    return await postprocess_annotations(annotations)


TOOLS = [search_terms, annotate_text]
