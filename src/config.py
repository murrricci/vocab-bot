from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    BOT_TOKEN: str
    DATABASE_URL: str
    OPENROUTER_API_KEY: str = ""
    LLM_MODEL: str = "google/gemma-3-12b-it:free"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
