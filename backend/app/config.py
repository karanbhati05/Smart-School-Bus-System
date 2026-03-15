from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Smart School Bus System"
    app_env: str = "dev"
    database_url: str = "sqlite:///./smart_bus.db"
    esp32_cam_stream_url: str = "http://127.0.0.1:8081/stream"
    attendance_source: str = "laptop_webcam"
    parent_access_token: str = "change-me"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
