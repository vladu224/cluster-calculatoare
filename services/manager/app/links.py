import uuid

API_ROOT = "/api/manager"


def root_url() -> str:
    return f"{API_ROOT}/"


def computers_url() -> str:
    return f"{API_ROOT}/computers"


def computer_url(computer_id: str) -> str:
    return f"{API_ROOT}/computers/{computer_id}"


def clusters_url() -> str:
    return f"{API_ROOT}/clusters"


def cluster_url(cluster_id: str) -> str:
    return f"{API_ROOT}/clusters/{cluster_id}"


def users_url() -> str:
    return f"{API_ROOT}/users"


def user_url(user_id: str) -> str:
    return f"{API_ROOT}/users/{user_id}"


def scripts_url() -> str:
    return f"{API_ROOT}/scripts"


def script_url(script_id: str) -> str:
    return f"{API_ROOT}/scripts/{script_id}"


def computer_scripts_url(computer_id: str) -> str:
    return f"{API_ROOT}/computers/{computer_id}/scripts"