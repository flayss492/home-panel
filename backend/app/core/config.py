from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

_BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_user: str
    postgres_password: str
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str
    cors_origins: str = "http://localhost:5173"
    # Имя:telegram_user_id через запятую — только эти ID получают доступ после проверки initData
    users: str = "Влад:123724,Маша:567890,Папа:111222"
    telegram_bot_token: str = ""
    session_secret: str = ""
    session_https_only: bool = False
    discount_cards_data_dir: str = ""
    api_key: str = ""
    notify_token: str = ""
    bot_notify_url: str = "http://localhost:8081/notify"
    llm_base_url: str = "https://foundation-models.api.cloud.ru/v1"
    llm_model: str = "deepseek-ai/DeepSeek-V4.1-Flash-1017"

    @property
    def discount_cards_dir(self) -> Path:
        raw = (self.discount_cards_data_dir or "").strip()
        base = Path(raw) if raw else _BACKEND_ROOT / "data" / "discount_cards"
        return base

    @property
    def database_url(self) -> URL:
        # URL.create корректно экранирует спецсимволы в пароле
        return URL.create(
            "postgresql+psycopg2",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
