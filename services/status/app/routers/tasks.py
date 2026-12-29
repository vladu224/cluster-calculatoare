from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from app.access import check_task_access, task_query
from app.database import db, to_object_id
from app.links import task_url, tasks_url
from app.pagination import PageParams, fetch_page, page_links, page_params
from app.schemas import Link, TaskList, TaskSummary, TaskTarget, TaskResult, TaskDetails
from app.security import CurrentUser, get_current_user


router = APIRouter(
    prefix="/tasks",
    tags=["tasks"],
    responses={
        401: {"description": "Missing or invalid token"},
    }
)


def get_username(task: dict) -> str | None:
    mongo_user = db.users.find_one({"_id": task["id_user"]})
    if mongo_user is None:
        return None
    return mongo_user["username"]


def get_task_or_404(task_id: str) -> dict:
    object_id = to_object_id(task_id)
    if object_id is None:
        raise HTTPException(404, "Invalid task ID")
    task = db.tasks.find_one({"_id": object_id})
    if task is None:
        raise HTTPException(404, "Task not found")
    return task


def to_task_summary(task: dict) -> TaskSummary:
    task_id = str(task["_id"])
    return TaskSummary(
        id=task_id,
        username=get_username(task),
        target=TaskTarget(
            id=str(task["target"]["id"]),
            type=task["target"]["type"]
        ),
        state=task.get("state", "pending"),
        status=task.get("status"),
        links={"self": Link(href=task_url(task_id))}
    )


def to_task_result(result: dict) -> TaskResult:
    return TaskResult(
        id_comp=str(result["id_comp"]),
        IP=result.get("IP"),
        hostname=result.get("hostname"),
        status=result["status"],
        exit_code=result.get("exit_code"),
        stdout=result.get("stdout", ""),
        stderr=result.get("stderr", ""),
        output_truncated=result.get("output_truncated", False),
        started=result.get("started"),
        finished=result.get("finished"),
    )


def to_task_details(task: dict) -> TaskDetails:
    task_id = str(task["_id"])
    results = []
    for result in task.get("results", []):
        results.append(to_task_result(result))

    return TaskDetails(
        id=task_id,
        username=get_username(task),
        id_script=str(task["id_script"]),
        target=TaskTarget(
            id=str(task["target"]["id"]),
            type=str(task["target"]["type"]),
        ),
        date=task.get("date"),
        state=task["state"],
        status=task.get("status"),
        message=task.get("message"),
        results=results,
        links={
            "self": Link(href=task_url(task_id)),
            "parent": Link(href=tasks_url()),
        }
    )


@router.get(
    "",
    response_model=TaskList
)
def list_tasks(
    state: Literal["pending", "active", "finished"] | None = Query(None),
    status: Literal["succeeded", "failed", "partial", "error"] | None = Query(None),
    params: PageParams = Depends(page_params),
    user: CurrentUser = Depends(get_current_user)
):
    query = task_query(user)
    tasks = []
    total = 0
    if query is not None:
        if state is not None:
            query["state"] = state
        if status is not None:
            query["status"] = status
        tasks, total = fetch_page(db.tasks, query, params)

    items = []
    for task in tasks:
        items.append(to_task_summary(task))

    filters = {"state": state, "status": status}
    links = page_links(tasks_url(), params, total, filters)

    return TaskList(
        items=items,
        links=links,
    )


@router.get(
    "/{task_id}",
    response_model=TaskDetails,
    responses={
        403: {"description": "Maintainer reading a task launched by another user"},
        404: {"description": "Invalid task ID or task not found"}
    },
)
def get_task(
    task_id: str,
    user: CurrentUser = Depends(get_current_user),
):
    task = get_task_or_404(task_id)
    check_task_access(user, task)
    return to_task_details(task)