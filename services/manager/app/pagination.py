import math
from dataclasses import dataclass

from fastapi import Query
from pymongo.collection import Collection

from app.links import root_url
from app.schemas import Link


@dataclass(frozen=True)
class PageParams:
    page: int
    items_per_page: int


def page_params(
    page: int = Query(default=1, ge=1),
    items_per_page: int = Query(default=10, ge=1, le=100),
) -> PageParams:
    return PageParams(page=page, items_per_page=items_per_page)


def fetch_page(
    collection: Collection,
    query: dict,
    params: PageParams
) -> tuple[list[dict], int]:
    total = collection.count_documents(query)
    skip = (params.page - 1) * params.items_per_page
    items = list(collection.find(query).sort("_id").skip(skip).limit(params.items_per_page))
    return items, total


def total_pages(
    total: int,
    items_per_page: int,
) -> int:
    return max(1, math.ceil(total / items_per_page))


def page_url(
    base_url: str,
    page: int,
    items_per_page: int,
) -> str:
    return Link(href=f"{base_url}?page={page}&items_per_page={items_per_page}")


def page_links(
    base_url: str,
    params: PageParams,
    total: int,
) -> dict[str, Link]:
    last = total_pages(total, params.items_per_page)
    links = {
        "self": page_url(base_url, params.page, params.items_per_page),
        "parent": Link(href=root_url()),
        "first": page_url(base_url, 1, params.items_per_page),
        "last": page_url(base_url, last, params.items_per_page),
    }

    if params.page > 1:
        links["prev"] = page_url(base_url, params.page - 1, params.items_per_page)
    if params.page < last:
        links["next"] = page_url(base_url, params.page + 1, params.items_per_page)
    return links