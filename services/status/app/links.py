API_ROOT = "/api/status"


def root_url() -> str:
    return f"{API_ROOT}/"


def tasks_url() -> str:
    return f"{API_ROOT}/tasks"


def task_url(task_id: str) -> str:
    return f"{API_ROOT}/tasks/{task_id}"