from math import ceil

from fastapi import Query
from pydantic import BaseModel

from app.links import root_url
from app.schemas import Link


class PageParams(BaseModel):
    page: int
    items_per_page: int


def page_params(
    page: int = Query(1, ge=1),
    items_per_page: int = Query(1, ge=1, le=100),
) -> PageParams:
    return PageParams(page=page, items_per_page=items_per_page)


def fetch_page(
    collection,
    query: dict,
    params: PageParams
) -> tuple[list[dict], int]:
    total = collection.count_documents(query)
    skip = (params.page - 1) * params.items_per_page
    cursor = collection.find(query).sort("_id").skip(skip).limit(params.items_per_page)
    return list(cursor), total


def total_pages(
    total: int,
    items_per_page: int
) -> int:
    if total == 0:
        return 1
    return ceil(total / items_per_page)


def page_url(
    base_url: str,
    page: int,
    items_per_page: int,
    filters: dict
) -> str:
    url = f"{base_url}?page={page}&items_per_page={items_per_page}"
    for name in filters:
        if filters[name] is not None:
            url = url + f"&{name}={filters[name]}"
    return url


def page_links(
    base_url: str,
    params: PageParams,
    total: int,
    filters: dict
) -> dict[str, Link]:
    last_page = total_pages(total, params.items_per_page)
    size = params.items_per_page

    links = {
        "self": Link(href=page_url(base_url, params.page, size, filters)),
        "parent": Link(href=root_url()),
        "first": Link(href=page_url(base_url, 1, size, filters)),
        "last": Link(href=page_url(base_url, last_page, size, filters)),
    }
    if params.page > 1:
        links["prev"] = Link(href=page_url(base_url, params.page - 1, size, filters))
    if params.page < last_page:
        links["next"] = Link(href=page_url(base_url, params.page + 1, size, filters))

    return links