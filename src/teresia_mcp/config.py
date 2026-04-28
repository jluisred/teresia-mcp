from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    teresia_api_url: str = "http://localhost:9393"
    teresia_api_key: str
    anthropic_api_key: str
    llm_enabled: bool = True
    mcp_transport: str = "stdio"
    mcp_port: int = 8000
    mcp_host: str = "0.0.0.0"
    rate_limit_delay_sec: float = 1.0
    default_page_size: int = 50
    max_items: int = 100


settings = Settings()
