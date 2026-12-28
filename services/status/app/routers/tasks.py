from fastapi import APIRouter, Depends

from app.access import task_query
from app.database import db
from app.links import task_url, tasks_url
from app.schemas import Link, TaskList, TaskSummary, TaskTarget
from app.security import CurrentUser, get_current_user


router = APIRouter(
    prefix="/tasks",
    tags=["tasks"],
    responses={
        401: {"description": "Missing or invalid token"},
    }
)


def to_task_summary(task: dict) -> TaskSummary:
    task_id = str(task["_id"])
    return TaskSummary(
        id=task_id,
        id_script=str(task["id_script"]),
        target=TaskTarget(
            id=str(task["target"]["id"]),
            type=task["target"]["type"]
        ),
        date=task["date"],
        state=task["state"],
        status=task.get("status"),
        message=task.get("message"),
        links={"self": Link(href=task_url(task_id))}
    )


@router.get(
    "",
    response_model=TaskList
)
def list_tasks(user: CurrentUser = Depends(get_current_user)):
    query = task_query(user)
    items = []
    if query is not None:
        for task in db.tasks.find(query).sort("_id"):
            items.append(to_task_summary(task))

    return TaskList(
        items=items,
        links={
            "self": Link(href=tasks_url())
        }
    )