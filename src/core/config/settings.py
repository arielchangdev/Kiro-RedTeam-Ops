"""
Application settings and configuration management.
Handles environment variables and configuration validation.
"""
import os
from typing import List, Optional
from pydantic import Field, validator
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # Application settings
    app_name: str = Field(default="Red Team Automation", env="APP_NAME")
    app_version: str = Field(default="1.0.0", env="APP_VERSION")
    debug: bool = Field(default=False, env="DEBUG")
    environment: str = Field(default="development", env="ENVIRONMENT")
    
    # API settings
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    api_prefix: str = Field(default="/api/v1", env="API_PREFIX")
    
    # Database settings
    mongodb_url: str = Field(env="MONGODB_URL")
    mongodb_database: str = Field(default="redteam_automation", env="MONGODB_DATABASE")
    
    # Redis settings
    redis_url: str = Field(default="redis://localhost:6379", env="REDIS_URL")
    redis_db: int = Field(default=0, env="REDIS_DB")
    
    # Security settings
    secret_key: str = Field(env="SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", env="JWT_ALGORITHM")
    jwt_expiration_hours: int = Field(default=24, env="JWT_EXPIRATION_HOURS")
    
    # File storage settings
    file_storage_path: str = Field(default="./storage", env="FILE_STORAGE_PATH")
    max_file_size_mb: int = Field(default=100, env="MAX_FILE_SIZE_MB")
    
    # Backup settings
    backup_dir: str = Field(default="./data/backups", env="BACKUP_DIR")
    
    # Tool integration settings
    nmap_path: str = Field(default="/usr/bin/nmap", env="NMAP_PATH")
    nuclei_path: str = Field(default="/usr/bin/nuclei", env="NUCLEI_PATH")
    metasploit_path: str = Field(default="/opt/metasploit-framework", env="METASPLOIT_PATH")
    
    # Logging settings
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: Optional[str] = Field(default=None, env="LOG_FILE")
    
    # Security constraints
    max_concurrent_exercises: int = Field(default=5, env="MAX_CONCURRENT_EXERCISES")
    exercise_timeout_hours: int = Field(default=24, env="EXERCISE_TIMEOUT_HOURS")
    
    # Localization settings
    default_language: str = Field(default="zh-TW", env="DEFAULT_LANGUAGE")
    supported_languages: List[str] = Field(default=["zh-TW", "en-US"], env="SUPPORTED_LANGUAGES")
    
    @validator('environment')
    def validate_environment(cls, v):
        """Validate environment setting."""
        allowed_environments = ['development', 'testing', 'staging', 'production']
        if v not in allowed_environments:
            raise ValueError(f'Environment must be one of: {allowed_environments}')
        return v
    
    @validator('log_level')
    def validate_log_level(cls, v):
        """Validate log level setting."""
        allowed_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in allowed_levels:
            raise ValueError(f'Log level must be one of: {allowed_levels}')
        return v.upper()
    
    @validator('secret_key')
    def validate_secret_key(cls, v):
        """Validate secret key is provided and secure."""
        if not v:
            raise ValueError('SECRET_KEY environment variable is required')
        if len(v) < 32:
            raise ValueError('SECRET_KEY must be at least 32 characters long')
        return v
    
    @validator('mongodb_url')
    def validate_mongodb_url(cls, v):
        """Validate MongoDB URL is provided."""
        if not v:
            raise ValueError('MONGODB_URL environment variable is required')
        return v
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """
    Get application settings instance.
    Uses LRU cache to ensure singleton behavior.
    
    Returns:
        Settings: Application settings instance
    """
    return Settings()