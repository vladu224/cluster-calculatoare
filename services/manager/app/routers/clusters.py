from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Response
from pymongo.errors import DuplicateKeyError

from app.database import db, to_object_id, to_strings
from app.dependencies import require_json
from app.links import cluster_url, clusters_url
from app.pagination import PageParams, fetch_page, page_links, page_params, total_pages
from app.schemas import ClusterIn, ClusterList, ClusterOut, Link
from app.security import require_admin


router = APIRouter(
    prefix="/clusters",
    tags=["clusters"],
    dependencies=[Depends(require_admin)],
    responses={
        401: {"description": "Missing or invalid token"},
        403: {"description": "Administrator role required"},
    },
)


def to_cluster_out(cluster: dict) -> ClusterOut:
    cluster_id = str(cluster["_id"])
    return ClusterOut(
        id=cluster_id,
        name=cluster["name"],
        id_comp=to_strings(cluster["id_comp"]),
        id_users=to_strings(cluster["id_users"]),
        links={
            "self": Link(href=cluster_url(cluster_id)),
            "parent": Link(href=clusters_url()),
        }
    )


def get_cluster_or_404(cluster_id: str) -> dict:
    object_id = to_object_id(cluster_id)
    if object_id is None:
        raise HTTPException(404, "Cluster not found")

    cluster = db.clusters.find_one({"_id": object_id})
    if cluster is None:
        raise HTTPException(404, "Cluster not found")

    return cluster


def build_document(
    body: ClusterIn,
    computer_ids: list[ObjectId],
    user_ids: list[ObjectId]
) -> dict:
    return {
        "name": body.name,
        "id_comp": computer_ids,
        "id_users": user_ids,
    }


@router.get(
    "",
    response_model=ClusterList,
)
def list_clusters(params: PageParams = Depends(page_params)):
    clusters, total = fetch_page(db.clusters, {}, params)

    items = []
    for cluster in clusters:
        items.append(to_cluster_out(cluster))

    return ClusterList(
        items=items,
        page=params.page,
        items_per_page=params.items_per_page,
        total_items=total,
        total_pages=total_pages(total, params.items_per_page),
        links=page_links(clusters_url(), params, total)
    )


@router.post(
    "",
    status_code=201,
    response_model=ClusterOut,
    dependencies=[Depends(require_json)],
    responses={
        409: {"description": "Cluster name already in use"},
        415: {"description": "Content-Type must be application/json"},
    },
)
def create_cluster(
    body: ClusterIn,
    response: Response
):
    document = build_document(body, [], [])

    try:
        result = db.clusters.insert_one(document)
    except DuplicateKeyError:
        raise HTTPException(409, "Cluster name already in use")

    response.headers["Location"] = cluster_url(str(result.inserted_id))
    return to_cluster_out(document)


@router.get(
    "/{cluster_id}",
    response_model=ClusterOut,
    responses={
        404: {"description": "Cluster not found"}
    },
)
def get_cluster(cluster_id: str):
    cluster = get_cluster_or_404(cluster_id)
    return to_cluster_out(cluster)


@router.put(
    "/{cluster_id}",
    dependencies=[Depends(require_json)],
    responses={
        201: {"description": "Cluster created"},
        204: {"description": "Cluster replaced"},
        409: {"description": "Cluster name already in use"},
        415: {"description": "Content-Type must be application/json"},
    },
)
def replace_cluster(cluster_id: str, body: ClusterIn):
    object_id = to_object_id(cluster_id)
    if object_id is None:
        raise HTTPException(422, "Invalid cluster id")

    existing = db.clusters.find_one({"_id": object_id})
    computer_ids = []
    user_ids = []
    if existing is not None:
        computer_ids = existing["id_comp"]
        user_ids = existing["id_users"]

    document = build_document(body, computer_ids, user_ids)

    try:
        db.clusters.replace_one({"_id": object_id}, document, upsert=True)
    except DuplicateKeyError:
        raise HTTPException(409, "Cluster name already in use")

    if existing is None:
        return Response(status_code=201, headers={"Location": cluster_url(cluster_id)})
    return Response(status_code=204)


@router.delete(
    "/{cluster_id}",
    status_code=204,
    responses={
        404: {"description": "Cluster not found"}
    },
)
def delete_cluster(cluster_id: str):
    cluster = get_cluster_or_404(cluster_id)
    object_id = cluster["_id"]
    db.clusters.delete_one({"_id": object_id})
    return Response(status_code=204)