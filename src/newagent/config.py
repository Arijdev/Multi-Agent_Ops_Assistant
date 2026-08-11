from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    google_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash"

    google_oauth_client_secrets: str = "client_secret.json"
    google_oauth_redirect_uri: str = ""
    google_oauth_token_file: str = ".google_token.json"

    serpapi_api_key: str = ""

    email_imap_host: str = "imap.gmail.com"
    email_imap_port: int = 993
    email_smtp_host: str = "smtp.gmail.com"
    email_smtp_port: int = 587
    email_address: str = ""
    email_password: str = ""


settings = Settings()
