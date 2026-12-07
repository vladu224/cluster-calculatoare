from pydantic import BaseModel, IPvAnyAddress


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