import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import ComputerStatus


class Link(BaseModel):
    href: str


class ComputerIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    hostname: str = Field(min_length=1, max_length=255)
    ssh_port: int = Field(default=22, ge=1, le=65535)
    ssh_user: str = Field(default="maint", min_length=1, max_length=50)


class ComputerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    hostname: str
    ssh_port: int
    ssh_user: str
    status: ComputerStatus
    last_seen_at: datetime | None
    created_at: datetime
    links: dict[str, Link]


class ComputerList(BaseModel):
    items: list[ComputerOut]
    page: int
    items_per_page: int
    total_items: int
    total_pages: int
    links: dict[str, Link]


class ClusterIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None


class ClusterComputerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    hostname: str
    status: ComputerStatus
    links: dict[str, Link]


class ClusterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime
    links: dict[str, Link]


class ClusterDetail(ClusterOut):
    computers: list[ClusterComputerOut]


class ClusterList(BaseModel):
    items: list[ClusterOut]
    page: int
    items_per_page: int
    total_items: int
    total_pages: int
    links: dict[str, Link]


class ClusterComputersAdd(BaseModel):
    computer_ids: list[uuid.UUID] = Field(min_length=1)