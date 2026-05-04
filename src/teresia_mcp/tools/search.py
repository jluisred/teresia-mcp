from teresia_mcp.api_client import client
from teresia_mcp.llm_router import preprocess_search, postprocess_annotations


def _format_search_results(items: list, query: str, limit: int) -> str:
    if not items:
        return f"No results found for '{query}'."
    lines = [
        f"- {r.get('prefLabel', '?')} [{r.get('ontologyAcronym', '?')}] — {r.get('@id', '?')}"
        for r in items[:limit]
    ]
    return f"Results for '{query}' ({len(items)} found):\n" + "\n".join(lines)


async def _run_search(q: str, ontologies: list[str] | None, require_exact: bool, include_properties: bool, limit: int) -> str:
    api_params: dict = {"q": q, "pagesize": limit}
    if ontologies:
        api_params["ontologies"] = ",".join(ontologies)
    if require_exact:
        api_params["require_exact_match"] = "true"
    if include_properties:
        api_params["include_properties"] = "true"
    data = await client.get("/search", params=api_params)
    items = data.get("collection", []) if isinstance(data, dict) else []
    return _format_search_results(items, q, limit)


async def search_terms(
    query: str,
    ontologies: list[str] | None = None,
    require_exact: bool = False,
    include_properties: bool = False,
    limit: int = 20,
) -> str:
    """Search for terms/concepts across ontologies using an exact keyword query.

    Use this when you already know the term to search for. For natural language
    queries (e.g. 'find metabolic conditions related to blood sugar'), use smart_search instead.

    Args:
        query: Keyword or exact term to search (e.g. 'diabetes mellitus')
        ontologies: Optional list of ontology acronyms to restrict search (e.g. ["SNOMEDCT", "ICD10"])
        require_exact: Only return exact label matches
        include_properties: Also search in property values
        limit: Max results to return (default 20)
    """
    return await _run_search(query, ontologies, require_exact, include_properties, limit)


async def smart_search(
    text: str,
    ontologies: list[str] | None = None,
    limit: int = 20,
) -> str:
    """Search for ontology concepts using a natural language description.

    Claude Haiku translates the free-text description into precise API search
    parameters before querying. Use this when the input is unstructured (e.g.
    user-typed text or a clinical narrative fragment). For structured keyword
    queries, use search_terms instead.

    Args:
        text: Natural language description of what to find (e.g. 'metabolic disorders affecting blood sugar')
        ontologies: Optional hint for which ontologies to search (e.g. ["SNOMEDCT"])
        limit: Max results to return (default 20)
    """
    params = await preprocess_search(text, ontologies)
    return await _run_search(
        params["q"],
        params.get("ontologies") or ontologies,
        bool(params.get("require_exact_match")),
        bool(params.get("include_properties")),
        limit,
    )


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


TOOLS = [search_terms, smart_search, annotate_text]
