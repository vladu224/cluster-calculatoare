from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mongo_url: str = "mongodb://mongo:27017/?replicaSet=rs0"
    mongo_db: str = "cluster_db"
    auth_target: str = "auth:50051"
    scripts_dir: str = "/var/lib/lab-manager/scripts"
    job_status_url: str | None = None
    executor_socket: str | None = None

settings = Settings()