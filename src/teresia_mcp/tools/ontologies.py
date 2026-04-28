import json
from teresia_mcp.api_client import client


async def browse_ontologies(domain: str | None = None, limit: int = 50) -> str:
    """List all ontologies in TeresIA with key metadata. Optionally filter by domain."""
    params = {"display": "acronym,name,metrics"}
    if domain:
        params["domain"] = domain
    items = await client.get_all("/ontologies", max_items=limit, params=params)
    lines = []
    for o in items:
        metrics = o.get("metrics") or {}
        classes = metrics.get("classes", "?")
        lines.append(f"- {o.get('acronym', '?')}: {o.get('name', '?')} ({classes} classes)")
    return "\n".join(lines) if lines else "No ontologies found."


async def get_ontology(acronym: str) -> str:
    """Get full details for a specific ontology including latest submission info."""
    data = await client.get(f"/ontologies/{acronym}", params={"display": "all", "include": "all"})
    sub = data.get("latestSubmission") or {}
    status_raw = sub.get("submissionStatus", [{}])
    if isinstance(status_raw, list) and status_raw:
        status = status_raw[-1].get("status", "unknown")
    else:
        status = sub.get("status", "unknown")
    description = (sub.get("description") or data.get("description", "No description"))
    return (
        f"Ontology: {data.get('name', acronym)}\n"
        f"Acronym: {data.get('acronym', acronym)}\n"
        f"Version: {sub.get('version', 'unknown')}\n"
        f"Status: {status}\n"
        f"Format: {sub.get('hasOntologyLanguage', 'unknown')}\n"
        f"Description: {str(description)[:300]}"
    )


async def download_ontology_info(acronym: str) -> str:
    """Get download URL and format info for an ontology."""
    data = await client.get(f"/ontologies/{acronym}/download")
    links = data.get("links", {}) if isinstance(data, dict) else {}
    download_url = links.get("download", data.get("@id", "unknown"))
    return f"Download URL for {acronym}: {download_url}\nRaw info: {json.dumps(data, indent=2)[:500]}"


TOOLS = [browse_ontologies, get_ontology, download_ontology_info]
