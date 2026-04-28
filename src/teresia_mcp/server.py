import os
from mcp.server.fastmcp import FastMCP
from teresia_mcp.tools import ontologies, concepts, search, mappings, notes, admin

mcp = FastMCP(
    "teresia-mcp",
    instructions=(
        "MCP server for TeresIA OntoPortal — browse ontologies, navigate SKOS hierarchies, "
        "search and annotate terminology, explore cross-ontology mappings, and manage discussions."
    ),
)

for _module in [ontologies, concepts, search, mappings, notes, admin]:
    for _fn in _module.TOOLS:
        mcp.tool()(_fn)


def main():
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    if transport == "sse":
        mcp.settings.port = int(os.getenv("MCP_PORT", "8000"))
        mcp.settings.host = os.getenv("MCP_HOST", "0.0.0.0")
    mcp.run(transport=transport)


if __name__ == "__main__":
    main()
