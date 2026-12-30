from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Response
from pymongo.errors import DuplicateKeyError
from uuid import UUID

from app.access import check_access, get_query
from app.database import db, to_object_id, to_strings, client
from app.dependencies import require_json
from app.links import cluster_url, clusters_url
from app.pagination import PageParams, fetch_page, page_links, page_params, total_pages
from app.schemas import ClusterIn, ClusterList, ClusterOut, Link, AssignmentIn
from app.security import CurrentUser, get_current_user, require_admin
from app.routers.computers import get_computer_or_404
from app.mongo_user import get_or_create_user
from app.routers.scripts import get_script_or_404


router = APIRouter(
    prefix="/clusters",
    tags=["clusters"],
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
        raise HTTPException(404, "Invalid ID, cluster not found")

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


def has_same_scripts(
    computer: dict,
    cluster: dict
) -> bool:
    if len(cluster["id_comp"]) == 0:
        return True

    first_member = db.computers.find_one({"_id": cluster["id_comp"][0]})
    return sorted(first_member["id_script"]) == sorted(computer["id_script"])



@router.get(
    "",
    response_model=ClusterList,
)
def list_clusters(
    params: PageParams = Depends(page_params),
    user: CurrentUser = Depends(get_current_user),
):
    query = get_query(user)
    if query is None:
        clusters = []
        total = 0
    else:
        clusters, total = fetch_page(db.clusters, query, params)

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
    dependencies=[Depends(require_admin), Depends(require_json)],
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
def get_cluster(
    cluster_id: str,
    user: CurrentUser = Depends(get_current_user)
):
    cluster = get_cluster_or_404(cluster_id)
    check_access(user, cluster)
    return to_cluster_out(cluster)


@router.put(
    "/{cluster_id}",
    dependencies=[Depends(require_admin), Depends(require_json)],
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
    dependencies=[Depends(require_admin)],
    responses={
        404: {"description": "Cluster not found"}
    },
)
def delete_cluster(cluster_id: str):
    cluster = get_cluster_or_404(cluster_id)
    
    db.clusters.delete_one({"_id": cluster["_id"]})
    db.users.update_many(
        {"id_comp_clust.id": cluster["_id"]},
        {"$pull": {"id_comp_clust": {"id": cluster["_id"], "type": "cluster"}}}
    )

    return Response(status_code=204)


@router.put(
    "/{cluster_id}/computers/{computer_id}",
    dependencies=[Depends(require_admin)],
    responses={
        201: {"description": "Computer added to the cluster"},
        204: {"description": "Computer was already in the cluster"},
        404: {"description": "Cluster or computer not found"},
        409: {"description": "Computer is in another cluster or has different scripts"}
    },
)
def add_computer_to_cluster(
    cluster_id: str,
    computer_id: str,
):
    cluster = get_cluster_or_404(cluster_id)
    computer = get_computer_or_404(computer_id)

    cluster_of_computer = db.clusters.find_one({"id_comp": computer["_id"]})
    if cluster_of_computer is not None:
        if cluster_of_computer["_id"] == cluster["_id"]:
            return Response(status_code=204)
        raise HTTPException(409, "Computer already belongs to another cluster")

    if not has_same_scripts(computer, cluster):
        raise HTTPException(409, "Computer has different scripts than the cluster")

    db.clusters.update_one(
        {"_id": cluster["_id"]},
        {"$push": {"id_comp": computer["_id"]}}
    )
    return Response(status_code=201)


@router.delete(
    "/{cluster_id}/computers/{computer_id}",
    status_code=204,
    dependencies=[Depends(require_admin)],
    responses={
        404: {"description": "Cluster or computer not found, or computer not in the cluster"}
    }
)
def remove_computer_from_cluster(
    cluster_id: str,
    computer_id: str
):
    cluster = get_cluster_or_404(cluster_id)
    computer = get_computer_or_404(computer_id)

    if computer["_id"] not in cluster["id_comp"]:
        raise HTTPException(404, "Computer not in this cluster")

    db.clusters.update_one({"_id": cluster["_id"]}, {"$pull": {"id_comp": computer["_id"]}})
    return Response(status_code=204)


@router.put(
    "/{cluster_id}/users/{id_user_grpc}",
    dependencies=[Depends(require_admin), Depends(require_json)],
    responses={
        201: {"description": "Maintainer assigned"},
        204: {"description": "Maintainer was already assigned"},
        404: {"description": "Cluster not found"},
        415: {"description": "Content-Type must be application/json"},
    },
)
def assign_user_to_cluster(
    cluster_id: str,
    id_user_grpc: UUID,
    body: AssignmentIn,
):
    cluster = get_cluster_or_404(cluster_id)

    with client.start_session() as session:
        with session.start_transaction():
            user_id = get_or_create_user(str(id_user_grpc), body.username, session)

            if user_id in cluster["id_users"]:
                return Response(status_code=204)

            db.clusters.update_one(
                {"_id": cluster["_id"]},
                {"$push": {"id_users": user_id}},
                session=session
            )

            db.users.update_one(
                {"_id": user_id},
                {"$push": {"id_comp_clust": {"id": cluster["_id"], "type": "cluster"}}},
                session=session
            )

    return Response(status_code=201)


@router.delete(
    "/{cluster_id}/users/{id_user_grpc}",
    status_code=204,
    dependencies=[Depends(require_admin)],
    responses={
        404: {"description": "Cluster not found or maintainer not assigned"}
    },
)
def unassign_user_from_cluster(
    cluster_id: str,
    id_user_grpc: UUID,
):
    cluster = get_cluster_or_404(cluster_id)

    user = db.users.find_one({"id_user_grpc": str(id_user_grpc)})
    if user is None or user["_id"] not in cluster["id_users"]:
        raise HTTPException(404, "Maintainer not found or is not assigned to this cluster")

    with client.start_session() as session:
        with session.start_transaction():
            db.clusters.update_one(
                {"_id": cluster["_id"]},
                {"$pull": {"id_users": user["_id"]}},
                session=session
            )

            db.users.update_one(
                {"_id": user["_id"]},
                {"$pull": {"id_comp_clust": {"id": cluster["_id"], "type": "cluster"}}},
                session=session
            )

    return Response(status_code=204)


@router.put(
    "/{cluster_id}/scripts/{script_id}",
    dependencies=[Depends(require_admin)],
    responses={
        201: {"description": "Script installed on all computers in the cluster"},
        204: {"description": "Script was already installed"},
        404: {"description": "Cluster or script not found"},
        409: {"description": "Cluster has no computers"},
    }
)
def install_script_on_cluster(
    cluster_id: str,
    script_id: str,
):
    cluster = get_cluster_or_404(cluster_id)
    script = get_script_or_404(script_id)

    if len(cluster["id_comp"]) == 0:
        raise HTTPException(409, "Cluster has no computers")

    first_computer = db.computers.find_one({"_id": cluster["id_comp"][0]})

    if script["_id"] in first_computer["id_script"]:
        return Response(status_code=204)

    db.computers.update_many(
        {"_id": {"$in": cluster["id_comp"]}},
        {"$push": {"id_script": script["_id"]}},
    )
    return Response(status_code=201)


@router.delete(
    "/{cluster_id}/scripts/{script_id}",
    status_code=204,
    dependencies=[Depends(require_admin)],
    responses={
        404: {"description": "Cluster/Script not found, or cluster has no computers or script not installed on the cluster"}
    },
)
def remove_script_from_cluster(
    cluster_id: str,
    script_id: str,
):
    cluster = get_cluster_or_404(cluster_id)
    script = get_script_or_404(script_id)

    if len(cluster["id_comp"]) == 0:
        raise HTTPException(404, "Cluster has no computers")

    first_computer = db.computers.find_one({"_id": cluster["id_comp"][0]})
    if cluster is None or script["_id"] not in first_computer["id_script"]:
        raise HTTPException(404, "Script is not installed on this cluster")

    db.computers.update_many(
        {"_id": {"$in": cluster["id_comp"]}},
        {"$pull": {"id_script": script["_id"]}}
    )
    return Response(status_code=204)