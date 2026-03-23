from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # ClicData OAuth2
    clicdata_base_url: str = "https://api.clicdata.com"
    clicdata_client_id: str
    clicdata_client_secret: str

    # MCP server
    mcp_host: str = "0.0.0.0"
    mcp_port: int = 8000
    mcp_auth_token: str | None = None  # Bearer token pour sécuriser l'accès public


settings = Settings()
