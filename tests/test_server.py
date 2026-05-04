def test_all_tools_registered():
    from teresia_mcp.server import mcp
    registered = list(mcp._tool_manager._tools.keys())
    expected = [
        "browse_ontologies", "get_ontology", "download_ontology_info",
        "get_concept", "get_root_concepts", "navigate_hierarchy",
        "get_concept_subtree", "find_paths_to_root",
        "search_terms", "smart_search", "annotate_text",
        "get_concept_mappings", "find_cross_ontology_mappings",
        "list_notes", "create_note",
        "get_ontologies_report", "trigger_parsing",
    ]
    for name in expected:
        assert name in registered, f"Tool '{name}' not registered in MCP server"


def test_server_name():
    from teresia_mcp.server import mcp
    assert mcp.name == "teresia-mcp"
