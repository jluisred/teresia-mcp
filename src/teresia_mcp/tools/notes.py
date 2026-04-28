from teresia_mcp.api_client import client


async def list_notes(ontology: str, concept_id: str | None = None, limit: int = 20) -> str:
    """List discussion notes on an ontology or a specific concept."""
    params: dict = {"ontologies": ontology}
    if concept_id:
        params["class"] = concept_id
    items = await client.get_all("/notes", max_items=limit, params=params)
    if not items:
        return f"No notes found for {ontology}."
    lines = []
    for n in items:
        creator = (n.get("creator") or {}).get("username", "unknown")
        date = str(n.get("created", "?"))[:10]
        lines.append(f"[{date}] {creator}: {n.get('subject', '(no subject)')}\n  {str(n.get('body', ''))[:150]}")
    return f"Notes for {ontology} ({len(lines)} total):\n\n" + "\n\n".join(lines)


async def create_note(ontology: str, subject: str, body: str, concept_id: str | None = None) -> str:
    """Add a discussion note to an ontology or concept."""
    payload: dict = {
        "subject": subject,
        "body": body,
        "relatedOntology": f"http://data.bioontology.org/ontologies/{ontology}",
        "type": "Note",
    }
    if concept_id:
        payload["relatedClass"] = concept_id
    data = await client.post("/notes", json=payload)
    note_id = data.get("@id", "unknown")
    return f"Note created successfully.\nID: {note_id}\nSubject: {subject}"


TOOLS = [list_notes, create_note]
