from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mongo_url: str = "mongodb://mongo:27017/?replicaSet=rs0"
    mongo_db: str = "cluster_db"
    auth_target: str = "auth:50051"
    scripts_dir: str = "/var/lib/lab-manager/scripts"
    job_status_url: str = "http://localhost:8080/api/status"
    executor_socket: str = "/run/lab-manager/ipc/executor.sock"

settings = Settings()