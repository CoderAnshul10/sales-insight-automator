from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    # ── App ──────────────────────────────────────────────────────────────────
    ENVIRONMENT: str = "development"
    SECRET_KEY: str = "change-me-in-production-use-openssl-rand-hex-32"
    API_KEY: str = ""  # Optional: bearer token auth for API endpoints

    # ── CORS & Hosts ─────────────────────────────────────────────────────────
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "https://*.vercel.app",
    ]
    TRUSTED_HOSTS: List[str] = ["*"]

    # ── AI ───────────────────────────────────────────────────────────────────
    GEMINI_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    AI_PROVIDER: str = "gemini"  # "gemini" | "groq"
    AI_MODEL_GEMINI: str = "gemini-1.5-flash"
    AI_MODEL_GROQ: str = "llama3-8b-8192"

    # ── Email ─────────────────────────────────────────────────────────────────
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM_NAME: str = "Sales Insight Automator"
    EMAIL_FROM_ADDRESS: str = ""

    # ── File Upload ───────────────────────────────────────────────────────────
    MAX_FILE_SIZE_MB: int = 10
    ALLOWED_EXTENSIONS: List[str] = [".csv", ".xlsx", ".xls"]

    # ── Rate Limiting ─────────────────────────────────────────────────────────
    RATE_LIMIT_ANALYZE: str = "10/minute"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
