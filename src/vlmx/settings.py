from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="VLM_", env_file=".env", extra="ignore")

    model: str = "Qwen/Qwen2.5-VL-7B-Instruct"
    base_url: str = "http://localhost:8000/v1"
    api_key: str = "EMPTY"
    max_retries: int = 2
    max_image_side: int = 1600
    temperature: float = 0.0
    timeout_s: float = 120.0


settings = Settings()
