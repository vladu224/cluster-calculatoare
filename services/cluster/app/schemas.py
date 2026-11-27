import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import StationStatus


class StationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    hostname: str = Field(min_length=1, max_length=255)
    ssh_port: int = Field(default=22, ge=1, le= 65535)
    ssh_user: str = Field(default="maint", min_length=1, max_length=50)


class StationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    hostname: str | None = Field(default=None, min_length=1, max_length=255)
    ssh_port: int | None = Field(default=None, ge=1, le=65535)
    ssh_user: str | None = Field(default=None, min_length=1, max_length=50)


class StationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    hostname: str
    ssh_port: int
    ssh_user: str
    status: StationStatus
    last_seen_at: datetime | None
    created_at: datetime


class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None


class GroupUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None


class GroupOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str
    created_at: datetime


class GroupDetail(GroupOut):
    stations: list[StationOut]


class GroupStationsAdd(BaseModel):
    station_ids: list[uuid.UUID] = Field(min_length=1) 