from datetime import datetime

from pydantic import BaseModel


class Link(BaseModel):
    href: str


class TaskTarget(BaseModel):
    id: str
    type: str


class TaskSummary(BaseModel):
    id: str
    username: str | None = None
    target: TaskTarget
    state: str
    status: str | None = None
    links: dict[str, Link]


class TaskList(BaseModel):
    items: list[TaskSummary]
    links: dict[str, Link]


class TaskResult(BaseModel):
    id_comp: str
    IP: str | None = None
    hostname: str | None = None
    status: str
    exit_code: int | None = None
    stdout: str = ""
    stderr: str = ""
    output_truncated: bool = False
    started: datetime | None = None
    finished: datetime | None = None


class TaskDetails(BaseModel):
    id: str
    username: str | None = None
    id_script: str
    target: TaskTarget
    date: datetime | None = None
    state: str
    status: str | None = None
    message: str | None = None
    results: list[TaskResult] = []
    links: dict[str, Link]


class NotificationSession(BaseModel):
    session_token: str
    links: dict[str, Link]