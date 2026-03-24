from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    fred_api_key: str = ""
    finnhub_api_key: str = ""
    cache_ttl_seconds: int = 300
    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
