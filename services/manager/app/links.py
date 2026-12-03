import uuid

API_ROOT = "/api/manager"


def computers_url() -> str:
    return f"{API_ROOT}/computers"


def computer_url(computer_id: uuid.UUID) -> str:
    return f"{API_ROOT}/computers/{computer_id}"


def clusters_url() -> str:
    return f"{API_ROOT}/clusters"


def cluster_url(cluster_id: uuid.UUID) -> str:
    return f"{API_ROOT}/clusters/{cluster_id}"