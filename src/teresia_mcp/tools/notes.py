import httpx
from teresia_mcp.api_client import client


async def list_notes(ontology: str, concept_id: str | None = None, limit: int = 20) -> str:
    """List discussion notes on an ontology or a specific concept.

    Args:
        ontology: Ontology acronym (e.g. 'SNOMED')
        concept_id: Optional concept URI to filter notes for a specific concept
        limit: Max number of notes to return
    """
    # Use the ontology-specific endpoint which filters correctly by acronym
    if concept_id:
        try:
            import urllib.parse
            encoded = urllib.parse.quote(concept_id, safe="")
            items = await client.get_all(
                f"/ontologies/{ontology}/classes/{encoded}/notes",
                max_items=limit,
            )
        except httpx.HTTPStatusError:
            items = []
    else:
        try:
            items = await client.get_all(
                f"/ontologies/{ontology}/notes",
                max_items=limit,
            )
        except httpx.HTTPStatusError:
            items = []

    if not items:
        return f"No notes found for {ontology}."
    lines = []
    for n in items:
        creator = (n.get("creator") or {}).get("username", "unknown") if isinstance(n.get("creator"), dict) else str(n.get("creator", "unknown"))
        date = str(n.get("created", "?"))[:10]
        lines.append(f"[{date}] {creator}: {n.get('subject', '(no subject)')}\n  {str(n.get('body', ''))[:150]}")
    return f"Notes for {ontology} ({len(lines)} total):\n\n" + "\n\n".join(lines)


async def create_note(ontology: str, subject: str, body: str, concept_id: str | None = None) -> str:
    """Add a discussion note to an ontology or concept.

    NOTE: This tool requires the TeresIA API to have the Goo model conflict resolved
    (models/notes/note.rb and models/ontolex/note.rb both register as ':note', which
    prevents the API from resolving creator and relatedOntology from URI strings).
    Until that is fixed in the API, note creation will return a validation error.

    Args:
        ontology: Ontology acronym (e.g. 'SNOMED')
        subject: Note subject/title
        body: Note body text
        concept_id: Optional concept URI to attach the note to
    """
    from teresia_mcp.config import settings

    api_base = settings.teresia_api_url.rstrip("/")

    # Fetch the actual internal URI for the ontology and the current user
    try:
        ont_data = await client.get(f"/ontologies/{ontology}")
        ont_uri = ont_data.get("@id", f"{api_base}/ontologies/{ontology}")
    except httpx.HTTPStatusError:
        return f"Could not find ontology '{ontology}'. Make sure the acronym is correct."

    try:
        # Try the current user endpoint
        user_data = await client.get("/users/admin")
        creator_uri = user_data.get("@id", f"{api_base}/users/admin")
    except httpx.HTTPStatusError:
        creator_uri = f"{api_base}/users/admin"

    payload: dict = {
        "subject": subject,
        "body": body,
        "relatedOntology": [ont_uri],
        "creator": creator_uri,
        "type": "Note",
    }
    if concept_id:
        payload["relatedClass"] = [concept_id]

    try:
        data = await client.post("/notes", json=payload)
        note_id = data.get("@id", "unknown")
        return f"Note created successfully.\nID: {note_id}\nSubject: {subject}"
    except httpx.HTTPStatusError as e:
        status = e.response.status_code
        if status == 422:
            return (
                f"Could not create note (API validation error 422).\n\n"
                f"This is a known issue in the TeresIA API: the Note model has a naming conflict "
                f"between models/notes/note.rb and models/ontolex/note.rb (both register as Goo "
                f"model ':note'), which prevents the API from resolving the creator and "
                f"relatedOntology URI references during validation.\n\n"
                f"Workaround: create the note directly via the TeresIA web interface, or fix the "
                f"model naming conflict in ontologies_linked_data."
            )
        return f"Could not create note (HTTP {status}): {e.response.text[:200]}"


TOOLS = [list_notes, create_note]
