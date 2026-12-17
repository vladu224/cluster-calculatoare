from fastapi import APIRouter, Depends, HTTPException

from app.database import db, to_object_id
from app.links import cluster_url, computer_url, user_url, users_url
from app.pagination import PageParams, fetch_page, page_links, page_params, total_pages
from app.schemas import AssignedItem, Link, UserList, UserOut
from app.security import require_admin


router = APIRouter(
    prefix="/users",
    tags=["users"],
    dependencies=[Depends(require_admin)],
    responses={
        401: {"description": "Missing or invalid token"},
        403: {"description": "Administrator role required"}
    }
)


def to_user_out(user: dict) -> UserOut:
    user_id = str(user["_id"])

    assignments = []
    for assignment in user["id_comp_clust"]:
        target_id = str(assignment["id"])

        if assignment["type"] == "computer":
            link = Link(href=computer_url(target_id))
        else:
            link = Link(href=cluster_url(target_id))

        assignments.append(
            AssignedItem(id=target_id, type=assignment["type"], links={"self": link})
        )

    return UserOut(
        id=user_id,
        id_user_grpc=user["id_user_grpc"],
        username=user["username"],
        id_comp_clust=assignments,
        links={
            "self": Link(href=user_url(user_id)),
            "parent": Link(href=users_url()),
        },
    )


def get_user_or_404(user_id: str) -> dict:
    object_id = to_object_id(user_id)
    if object_id is None:
        raise HTTPException(404, "Invalid ID, user not found")

    user = db.users.find_one(
        {"_id": object_id}
    )

    if user is None:
        raise HTTPException(404, "User not found")

    return user


@router.get(
    "",
    response_model=UserList
)
def list_users(params: PageParams = Depends(page_params)):
    users, total = fetch_page(db.users, {}, params)

    items = []
    for user in users:
        items.append(to_user_out(user))

    return UserList(
        items=items,
        page=params.page,
        items_per_page=params.items_per_page,
        total_items=total,
        total_pages=total_pages(total, params.items_per_page),
        links=page_links(users_url(), params, total)
    )


@router.get(
    "/{user_id}",
    response_model=UserOut,
    responses={
        404: {"description": "User not found"}
    }
)
def get_user(
    user_id: str
):
    user = get_user_or_404(user_id)
    return to_user_out(user)