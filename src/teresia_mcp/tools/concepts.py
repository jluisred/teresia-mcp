import json
import urllib.parse
from typing import Literal
from teresia_mcp.api_client import client
from teresia_mcp.llm_router import summarize_tree


def _encode(concept_id: str) -> str:
    return urllib.parse.quote(concept_id, safe="")


def _fmt_concept(c: dict) -> str:
    label = c.get("prefLabel", c.get("@id", "?"))
    defn_raw = c.get("definition", "")
    defn = (defn_raw[0][:200] if defn_raw else "") if isinstance(defn_raw, list) else str(defn_raw)[:200]
    syns = ", ".join(c.get("synonym") or [])
    children = c.get("childrenCount", "?")
    return (
        f"Label: {label}\n"
        f"ID: {c.get('@id', '?')}\n"
        f"Definition: {defn}\n"
        f"Synonyms: {syns}\n"
        f"Children: {children}"
    )


async def get_concept(ontology: str, concept_id: str) -> str:
    """Fetch a concept with its label, definition, synonyms, and child count."""
    data = await client.get(
        f"/ontologies/{ontology}/classes/{_encode(concept_id)}",
        params={"display": "prefLabel,definition,synonym,hasChildren,childrenCount"}
    )
    return _fmt_concept(data)


async def get_root_concepts(ontology: str) -> str:
    """List the top-level (root) concepts of an ontology — entry points for hierarchy browsing."""
    items = await client.get_all(
        f"/ontologies/{ontology}/classes/roots",
        params={"display": "prefLabel,hasChildren,childrenCount"}
    )
    lines = [
        f"- {c.get('prefLabel', '?')} [{c.get('@id', '?')}] ({c.get('childrenCount', '?')} children)"
        for c in items
    ]
    return "\n".join(lines) if lines else "No root concepts found."


async def navigate_hierarchy(
    ontology: str,
    concept_id: str,
    direction: Literal["children", "parents", "ancestors", "descendants"],
    limit: int = 50,
) -> str:
    """Navigate the concept hierarchy. Direction: children, parents, ancestors, or descendants."""
    path = f"/ontologies/{ontology}/classes/{_encode(concept_id)}/{direction}"
    items = await client.get_all(path, max_items=limit, params={"display": "prefLabel"})
    lines = [f"- {c.get('prefLabel', '?')} [{c.get('@id', '?')}]" for c in items]
    header = f"{direction.capitalize()} of {concept_id} in {ontology} ({len(lines)} results):"
    return header + "\n" + ("\n".join(lines) if lines else "None found.")


async def get_concept_subtree(ontology: str, concept_id: str) -> str:
    """Get the subtree rooted at a concept, rendered as an indented outline."""
    data = await client.get(
        f"/ontologies/{ontology}/classes/{_encode(concept_id)}/tree",
        params={"display": "prefLabel,hasChildren,childrenCount"}
    )
    return await summarize_tree(data)


async def find_paths_to_root(ontology: str, concept_id: str) -> str:
    """Find all classification paths from a concept up to the root concepts."""
    data = await client.get(f"/ontologies/{ontology}/classes/{_encode(concept_id)}/paths_to_root")
    if not data:
        return "No paths found."
    paths = data if isinstance(data, list) else [data]
    result = []
    for i, path in enumerate(paths):
        nodes = path if isinstance(path, list) else [path]
        labels = [n.get("prefLabel", n.get("@id", "?")) for n in nodes]
        result.append(f"Path {i + 1}: " + " → ".join(labels))
    return "\n".join(result)


TOOLS = [get_concept, get_root_concepts, navigate_hierarchy, get_concept_subtree, find_paths_to_root]
