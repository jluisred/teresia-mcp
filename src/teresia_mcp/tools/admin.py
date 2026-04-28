import json
from teresia_mcp.api_client import client


async def get_ontologies_report() -> str:
    """Get the admin report of all ontologies: parse status, class counts, last parse time.
    Requires admin API key."""
    data = await client.get("/admin/ontologies_report")
    if not data:
        return "No report available."
    report = data if isinstance(data, dict) else {}
    lines = []
    for acronym, info in report.items():
        status = info.get("submissionStatus", "?")
        classes = info.get("classCount", "?")
        parsed = info.get("parseTime", "?")
        lines.append(f"- {acronym}: {status} | {classes} classes | last parsed: {parsed}")
    return f"Ontologies report ({len(lines)} ontologies):\n" + "\n".join(lines)


async def trigger_parsing(acronym: str, actions: list[str] | None = None) -> str:
    """Queue a reparse for an ontology submission. Requires admin API key.

    Args:
        acronym: Ontology acronym (e.g. 'SNOMED')
        actions: Actions to queue (default: ['parse']). Options: parse, index, metrics, mappings
    """
    actions = actions or ["parse"]
    params = {"actions": ",".join(actions)}
    data = await client.put(f"/admin/ontologies/{acronym}", params=params)
    return f"Queued for {acronym}: {', '.join(actions)}\nResponse: {json.dumps(data, indent=2)[:300]}"


TOOLS = [get_ontologies_report, trigger_parsing]
