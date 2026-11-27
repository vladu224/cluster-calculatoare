from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    auth_target: str = "auth:50051"


settings = Settings()