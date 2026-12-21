from fastapi import FastAPI
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Dellivery NDR Rescue"
    app_env: str = "development"

    tms_base_url: str = (
        "https://d2fx6o52qv8n2b.cloudfront.net"
    )
    tms_api_key: str = ""
    tms_requests_per_minute: int = 30

    gemini_api_key: str = ""
    gemini_model: str = ""

    supabase_url: str = ""
    supabase_service_role_key: str = ""

    eval_enabled: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()

app = FastAPI(
    title=settings.app_name,
    description="AI-powered delivery recovery platform",
    version="0.1.0",
)


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "status": "running",
        "version": "0.1.0",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
