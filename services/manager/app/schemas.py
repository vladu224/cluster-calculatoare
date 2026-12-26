from pydantic import BaseModel, IPvAnyAddress, Field
from typing import Literal

class Link(BaseModel):
    href: str


class ComputerIn(BaseModel):
    ip: IPvAnyAddress
    hostname: str | None = None
    id_script: list[str] = []


class ComputerOut(BaseModel):
    id: str
    ip: str
    hostname: str | None
    id_script: list[str]
    id_users: list[str]
    links: dict[str, Link]


class ComputerList(BaseModel):
    items: list[ComputerOut]
    page: int
    items_per_page: int
    total_items: int
    total_pages: int
    links: dict[str, Link]


class ClusterIn(BaseModel):
    name: str = Field(min_length=1)


class ClusterOut(BaseModel):
    id: str
    name: str
    id_comp: list[str]
    id_users: list[str]
    links: dict[str, Link]


class ClusterList(BaseModel):
    items: list[ClusterOut]
    page: int
    items_per_page: int
    total_items: int
    total_pages: int
    links: dict[str, Link]


class AssignmentIn(BaseModel):
    username: str = Field(min_length=1)


class AssignedItem(BaseModel):
    id: str
    type: str
    links: dict[str, Link]


class UserOut(BaseModel):
    id: str
    id_user_grpc: str
    username: str
    id_comp_clust: list[AssignedItem]
    links: dict[str, Link]


class UserList(BaseModel):
    items: list[UserOut]
    page: int
    items_per_page: int
    total_items: int
    total_pages: int
    links: dict[str, Link]


class ScriptOut(BaseModel):
    id: str
    name: str
    store_path: str
    store_comp: str
    is_active: bool
    links: dict[str, Link]


class ScriptList(BaseModel):
    items: list[ScriptOut]
    page: int
    items_per_page: int
    total_items: int
    total_pages: int
    links: dict[str, Link]


class ComputerScripts(BaseModel):
    items: list[ScriptOut | str]
    links: dict[str, Link]


class TaskTarget(BaseModel):
    id: str
    type: Literal["computer", "cluster"]


class TaskIn(BaseModel):
    id_script: str
    target: TaskTarget


class TaskAccepted(BaseModel):
    id: str
    state: str
    links: dict[str, Link]