from uuid import UUID

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Response, Query
from pymongo.errors import DuplicateKeyError

from app.access import check_access, get_query
from app.mongo_user import get_or_create_user
from app.dependencies import require_json
from app.database import db, to_object_id, to_strings, client
from app.links import computer_url, computers_url, computer_scripts_url
from app.pagination import PageParams, fetch_page, page_links, page_params, total_pages
from app.routers.scripts import to_script_out
from app.schemas import ComputerIn, ComputerList, ComputerOut, Link, AssignmentIn, ComputerScripts
from app.security import CurrentUser, get_current_user, require_admin



router = APIRouter(
    prefix="/computers",
    tags=["computers"],
    responses={
        401: {"description": "Missing or invalid token"},
        403: {"description": "Administrator role required, or not assigned to this computer"},
    },
)


def to_computer_out(computer: dict) -> ComputerOut:
    return ComputerOut(
        id=str(computer["_id"]),
        IP=computer["IP"],
        hostname=computer.get("hostname"),
        id_script=to_strings(computer["id_script"]),
        id_users=to_strings(computer["id_users"]),
        links={
            "self": Link(href=computer_url(str(computer["_id"]))),
            "parent": Link(href=computers_url()),
        }
    )


def get_computer_or_404(computer_id: str) -> dict:
    object_id = to_object_id(computer_id)
    if object_id is None:
        raise HTTPException(status_code=404, detail="Invalid ID, computer not found")

    computer = db.computers.find_one({"_id": object_id})
    if computer is None:
        raise HTTPException(status_code=404, detail="Computer not found")

    return computer


def get_scripts_or_422(id_script: list[str]) -> list[ObjectId]:
    script_ids = []
    for value in id_script:
        script_id = to_object_id(value)
        if script_id is None:
            raise HTTPException(422, f"Invalid script id: {value}")

        script = db.scripts.find_one({"_id": script_id})
        if script is None:
            raise HTTPException(422, f"Script {value} does not exist")

        script_ids.append(script_id)
    return script_ids


def build_document(
    body: ComputerIn,
    script_ids: list[ObjectId],
    user_ids: list[ObjectId]
) -> dict:
    document = {
        "IP": str(body.IP),
        "id_script": script_ids,
        "id_users": user_ids
    }
    if body.hostname:
        document["hostname"] = body.hostname
    return document


def is_in_cluster(computer_id: ObjectId) -> bool:
    cluster = db.clusters.find_one({"id_comp": computer_id})
    if cluster is None:
        return False
    return True


@router.get(
    "",
    response_model=ComputerList
)
def list_computers(
    params: PageParams = Depends(page_params),
    user: CurrentUser = Depends(get_current_user)
):
    query = get_query(user)
    if query is None:
        computers = []
        total = 0
    else:
        computers, total = fetch_page(db.computers, query, params)

    items = []
    for computer in computers:
        items.append(to_computer_out(computer))

    return ComputerList(
        items=items,
        page=params.page,
        items_per_page=params.items_per_page,
        total_items=total,
        total_pages=total_pages(total, params.items_per_page),
        links=page_links(computers_url(), params, total),
    )


@router.post(
    "",
    status_code=201,
    response_model=ComputerOut,
    dependencies=[Depends(require_admin), Depends(require_json)],
    responses={
        409: {"description": "IP or hostname already in use"},
        415: {"description": "Content-Type must be application/json"},
    }    
)
def create_computer(
    body: ComputerIn,
    response: Response
):
    script_ids = get_scripts_or_422(body.id_script)
    document = build_document(body, script_ids, [])

    try:
        result = db.computers.insert_one(document)
    except DuplicateKeyError:
        raise HTTPException(409, "IP or hostname already in use")

    response.headers["Location"] = computer_url(str(result.inserted_id))
    return to_computer_out(document)


@router.get(
    "/{computer_id}",
    response_model=ComputerOut,
    responses={
        404: {"description": "Computer not found"}
    }
)
def get_computer(
    computer_id: str,
    user: CurrentUser = Depends(get_current_user),
):
    computer = get_computer_or_404(computer_id)
    check_access(user, computer)
    return to_computer_out(computer)


@router.put(
    "/{computer_id}",
    dependencies=[Depends(require_admin), Depends(require_json)],
    responses={
        201: {"description": "Computer created"},
        204: {"description": "Computer replaced"},
        409: {"description": "IP or hostname already in use"},
        415: {"description": "Content-Type must be application/json"},
    },
)
def replace_computer(
    computer_id: str,
    body: ComputerIn,
):
    object_id = to_object_id(computer_id)
    if object_id is None:
        raise HTTPException(422, "Invalid computer id")

    existing = db.computers.find_one({"_id": object_id})
    user_ids = []
    if existing is not None:
        user_ids = existing["id_users"]

    script_ids = get_scripts_or_422(body.id_script)

    if existing is not None and is_in_cluster(object_id):
        if sorted(script_ids) != sorted(existing["id_script"]):
            raise HTTPException(409, "Scripts of a computer in a cluster can only be changed at cluster level")

    document = build_document(body, script_ids, user_ids)

    try:
        db.computers.replace_one({"_id": object_id}, document, upsert=True)
    except DuplicateKeyError:
        raise HTTPException(409, "IP or hostname already in use")

    if existing is None:
        return Response(status_code=201, headers={"Location": computer_url(computer_id)})
    return Response(status_code=204)


@router.delete(
    "/{computer_id}",
    status_code=204,
    dependencies=[Depends(require_admin)],
    responses={404: {"description": "Computer not found"}},
)
def delete_computer(
    computer_id: str
):
    computer = get_computer_or_404(computer_id)

    db.computers.delete_one({"_id": computer["_id"]})
    db.clusters.update_one(
        {"id_comp": computer["_id"]},
        {"$pull": {"id_comp": computer["_id"]}}
    )
    db.users.update_many(
        {"id_comp_clust.id": computer["_id"]},
        {"$pull": {"id_comp_clust": {"id": computer["_id"], "type": "computer"}}}
    )
    
    return Response(status_code=204)


@router.put(
    "/{computer_id}/users/{id_user_grpc}",
    dependencies=[Depends(require_admin), Depends(require_json)],
    responses={
        201: {"description": "Maintainer assigned"},
        204: {"description": "Maintainer already assigned"},
        404: {"description": "Computer not found"},
        415: {"description": "Content-Type must be application/json"},
    }
)
def assign_user_to_computer(
    computer_id: str,
    id_user_grpc: UUID,
    body: AssignmentIn
):
    computer = get_computer_or_404(computer_id)

    with client.start_session() as session:
        with session.start_transaction():
            user_id = get_or_create_user(str(id_user_grpc), body.username, session)

            if user_id in computer["id_users"]:
                return Response(status_code=204)

            db.computers.update_one(
                {"_id": computer["_id"]},
                {"$push": {"id_users": user_id}},
                session=session
            )

            db.users.update_one(
                {"_id": user_id},
                {"$push": {"id_comp_clust": {"id": computer["_id"], "type": "computer"}}},
                session=session,
            )

    return Response(status_code=201)


@router.delete(
    "/{computer_id}/users/{id_user_grpc}",
    status_code=204,
    dependencies=[Depends(require_admin)],
    responses={
        404: {"description": "Computer not found or maintainer not assigned"}
    }
)
def unassign_user_from_computer(
    computer_id: str,
    id_user_grpc: UUID,
):
    computer = get_computer_or_404(computer_id)

    user = db.users.find_one({"id_user_grpc": str(id_user_grpc)})
    if user is None or user["_id"] not in computer["id_users"]:
        raise HTTPException(404, "Maintainer doesn't exist or is not assigned to this computer")

    with client.start_session() as session:
        with session.start_transaction():
            db.computers.update_one(
                {"_id": computer["_id"]},
                {"$pull": {"id_users": user["_id"]}},
                session=session
            )

            db.users.update_one(
                {"_id": user["_id"]},
                {"$pull": {"id_comp_clust": {"id": computer["_id"], "type": "computer"}}},
                session=session
            )

    return Response(status_code=204)


@router.get(
    "/{computer_id}/scripts",
    response_model=ComputerScripts,
    responses={
        404: {"description": "Computer not found"}
    },
)
def list_computer_scripts(
    computer_id: str,
    is_active: bool | None = Query(None),
    verbose: bool = Query(False),
    user: CurrentUser = Depends(get_current_user),
):
    computer = get_computer_or_404(computer_id)
    check_access(user, computer)

    items = []
    for script_id in computer["id_script"]:
        script = db.scripts.find_one({"_id": script_id})
        if script is None:
            continue

        if is_active is not None and script.get("is_active", False) != is_active:
            continue

        if verbose:
            items.append(to_script_out(script))
        else:
            items.append(str(script["_id"]))            

    return ComputerScripts(
        items=items,
        links={
            "self": Link(href=computer_scripts_url(computer_id)),
            "parent": Link(href=computer_url(computer_id))
        },
    )