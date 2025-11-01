from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from typing import Optional

class Settings(BaseSettings):
    # Database Configuration
    database_user: str
    database_password: str
    database_host: str
    database_port: int
    database_name: str
    
    # Application Settings
    app_name: str
    media_root: str
    
    # OCR Configuration (Optional, Windows only)
    poppler_path: Optional[str] = None
    huggingface_token: str
    perplexity_api_key: str
    
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False
    )
    
    @property
    def database_url(self) -> str:
        """Construct synchronous database URL for SQLAlchemy"""
        return f"postgresql+psycopg2://{self.database_user}:{self.database_password}@{self.database_host}:{self.database_port}/{self.database_name}"
    
    @property
    def async_database_url(self) -> str:
        """Construct async database URL for SQLAlchemy"""
        return f"postgresql+asyncpg://{self.database_user}:{self.database_password}@{self.database_host}:{self.database_port}/{self.database_name}"

@lru_cache
def get_settings():
    """Cache settings to avoid re-reading .env file"""
    return Settings()
