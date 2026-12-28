from datetime import datetime

from pydantic import BaseModel


class Link(BaseModel):
    href: str


class TaskTarget(BaseModel):
    id: str
    type: str


class TaskSummary(BaseModel):
    id: str
    id_script: str
    target: TaskTarget
    date: datetime
    state: str
    status: str | None = None
    message: str | None = None
    links: dict[str, Link]


class TaskList(BaseModel):
    items: list[TaskSummary]
    links: dict[str, Link]