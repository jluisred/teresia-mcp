import pytest
import os
from unittest.mock import patch


def test_settings_load_from_env():
    with patch.dict(os.environ, {
        "TERESIA_API_URL": "http://myserver:9393",
        "TERESIA_API_KEY": "abc123",
        "ANTHROPIC_API_KEY": "sk-ant-test",
        "LLM_ENABLED": "true",
    }):
        import importlib
        import teresia_mcp.config as cfg
        importlib.reload(cfg)
        assert cfg.settings.teresia_api_url == "http://myserver:9393"
        assert cfg.settings.teresia_api_key == "abc123"
        assert cfg.settings.llm_enabled is True


def test_settings_defaults():
    with patch.dict(os.environ, {
        "TERESIA_API_KEY": "key",
        "ANTHROPIC_API_KEY": "ant-key",
        "TERESIA_API_URL": "http://localhost:9393",
        "LLM_ENABLED": "false",
    }, clear=True):
        import importlib
        import teresia_mcp.config as cfg
        importlib.reload(cfg)
        assert cfg.settings.teresia_api_url == "http://localhost:9393"
        assert cfg.settings.default_page_size == 50
        assert cfg.settings.max_items == 100
        assert cfg.settings.mcp_transport == "stdio"
