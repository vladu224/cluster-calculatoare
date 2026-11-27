import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import ComputerStatus


class ComputerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    hostname: str = Field(min_length=1, max_length=255)
    ssh_port: int = Field(default=22, ge=1, le=65535)
    ssh_user: str = Field(default="maint", min_length=1, max_length=50)


class ComputerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    hostname: str | None = Field(default=None, min_length=1, max_length=255)
    ssh_port: int | None = Field(default=None, ge=1, le=65535)
    ssh_user: str | None = Field(default=None, min_length=1, max_length=50)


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


class ClusterCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None


class ClusterUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None


class ClusterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime


class ClusterDetail(ClusterOut):
    computers: list[ComputerOut]


class ClusterComputersAdd(BaseModel):
    computer_ids: list[uuid.UUID] = Field(min_length=1)
