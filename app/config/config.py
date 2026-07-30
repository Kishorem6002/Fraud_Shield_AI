# FinGuard AI — Configuration Module
#
# Centralized configuration management using environment variables.
# Provides type-safe settings access throughout the application.

import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    Provides type-safe access to all configuration values with
    sensible defaults for development and production environments.
    """
    
    # Application
    app_name: str = Field(default="FinGuard AI", description="Application name")
    app_version: str = Field(default="1.0.0", description="Application version")
    debug: str = Field(default="false", description="Debug mode flag (accepts true/false/release etc.)")
    environment: str = Field(default="development", description="Runtime environment")
    
    # Logging
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log message format"
    )
    log_file: Optional[str] = Field(default=None, description="Optional log file path")
    
    # Paths
    project_root: Path = Field(
        default_factory=lambda: Path(__file__).parent.parent.parent,
        description="Project root directory"
    )
    demo_data_path: Path = Field(
        default=Path("demo_data"),
        description="Path to demo application data"
    )
    reports_path: Path = Field(
        default=Path("reports"),
        description="Path to output reports"
    )
    
    # ADB Configuration
    adb_timeout: int = Field(default=30, description="ADB command timeout in seconds")
    adb_retry_count: int = Field(default=3, description="ADB command retry attempts")
    
    # Groq API (primary LLM)
    groq_api_key: Optional[str] = Field(default=None, description="Groq API key")
    groq_model: str = Field(default="llama-3.3-70b-versatile", description="Groq model name")
    groq_max_tokens: int = Field(default=2048, description="Maximum tokens in Groq response")
    groq_temperature: float = Field(default=0.3, description="Groq response randomness (0-1)")

    # Gemini API (fallback LLM)
    gemini_api_key: Optional[str] = Field(default=None, description="Google Gemini API key")
    gemini_model: str = Field(default="gemini-2.0-flash", description="Gemini model name")
    gemini_max_tokens: int = Field(default=2048, description="Maximum tokens in response")
    gemini_temperature: float = Field(default=0.3, description="Response randomness (0-1)")
    
    # Risk Scoring Weights
    permission_weight: int = Field(default=40, description="Permission risk weight (max score)")
    developer_weight: int = Field(default=20, description="Developer risk weight (max score)")
    certificate_weight: int = Field(default=20, description="Certificate risk weight (max score)")
    reputation_weight: int = Field(default=20, description="Reputation risk weight (max score)")
    
    # Risk Level Thresholds
    risk_threshold_safe: int = Field(default=20, description="Upper threshold for SAFE level")
    risk_threshold_low: int = Field(default=40, description="Upper threshold for LOW level")
    risk_threshold_medium: int = Field(default=60, description="Upper threshold for MEDIUM level")
    risk_threshold_high: int = Field(default=80, description="Upper threshold for HIGH level")
    
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is a valid Python logging level."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return v_upper
    
    @field_validator("gemini_temperature")
    @classmethod
    def validate_temperature(cls, v: float) -> float:
        """Validate temperature is within valid range."""
        if not 0 <= v <= 1:
            raise ValueError("Temperature must be between 0 and 1")
        return v
    
    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment is a known value."""
        valid_envs = {"development", "staging", "production", "testing"}
        v_lower = v.lower()
        if v_lower not in valid_envs:
            raise ValueError(f"Invalid environment: {v}. Must be one of {valid_envs}")
        return v_lower
    
    def get_demo_data_dir(self) -> Path:
        """Return absolute path to demo data directory."""
        return self.project_root / self.demo_data_path
    
    def get_reports_dir(self) -> Path:
        """Return absolute path to reports directory."""
        return self.project_root / self.reports_path
    
    def is_debug(self) -> bool:
        """Return True only if debug is explicitly set to true/1/yes."""
        return self.debug.lower() in ("true", "1", "yes")

    def is_groq_configured(self) -> bool:
        """Check if Groq API is properly configured."""
        return bool(self.groq_api_key)

    def is_gemini_configured(self) -> bool:
        """Check if Gemini API is properly configured."""
        return bool(self.gemini_api_key)
    
    class Config:
        """Pydantic settings configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        env_ignore_empty = True


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    
    Uses LRU cache to ensure settings are loaded only once
    and reused throughout the application lifecycle.
    
    Returns:
        Settings: Application settings instance
    """
    logger.debug("Loading application settings")
    return Settings()


def configure_logging(settings: Settings) -> None:
    """
    Configure application logging based on settings.
    
    Sets up root logger with specified format and level.
    Optionally logs to file if log_file is configured.
    
    Args:
        settings: Application settings containing logging configuration
    """
    log_config = {
        "level": settings.log_level,
        "format": settings.log_format,
    }
    
    # Configure root logger
    logging.basicConfig(**log_config)
    
    # Set third-party loggers to WARNING to reduce noise
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("google").setLevel(logging.WARNING)
    logging.getLogger("google.auth").setLevel(logging.WARNING)
    
    # Add file handler if configured
    if settings.log_file:
        file_handler = logging.FileHandler(settings.project_root / settings.log_file)
        file_handler.setFormatter(logging.Formatter(settings.log_format))
        logging.root.addHandler(file_handler)
    
    logger.info(f"Logging configured - Level: {settings.log_level}, Environment: {settings.environment}")
