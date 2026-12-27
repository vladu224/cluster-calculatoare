from datetime import datetime, timezone
import logging

from fastapi import APIRouter, Depends, HTTPException, Response

from app.access import check_access, get_maintainer_id
from app.database import db
from app.dependencies import require_json
from app.executor_client import executor_available, send_task
from app.links import task_status_url
from app.routers.clusters import get_cluster_or_404
from app.routers.computers import get_computer_or_404
from app.routers.scripts import get_script_or_404
from app.schemas import Link, TaskAccepted, TaskIn
from app.security import CurrentUser, require_maintainer


log = logging.getLogger("tasks")


router = APIRouter(
    prefix="/tasks",
    tags=["tasks"],
    responses={
        401: {"description": "Missing or invalid token"},
        403: {"description": "Only an assigned maintainer can launch tasks"}
    }
)


@router.post(
    "",
    status_code=202,
    response_model=TaskAccepted,
    dependencies=[Depends(require_json)],
    responses={
        404: {"description": "Script or target not found"},
        409: {"description": "Script not installed on all target computers, or cluster is empty"},
        415: {"description": "Content-Type must be application/json"}
    }
)
def launch_task(
    body: TaskIn,
    response: Response,
    user: CurrentUser = Depends(require_maintainer)
):
    script = get_script_or_404(body.id_script)

    if not script.get("is_active", False):
        raise HTTPException(409, "Script is not active")

    if body.target.type == "computer":
        target = get_computer_or_404(body.target.id)
        computer_ids = [target["_id"]]
        executor_tip = "calculator"
    else:
        target = get_cluster_or_404(body.target.id)
        computer_ids = target["id_comp"]
        executor_tip = "cluster"

    check_access(user, target)

    if len(computer_ids) == 0:
        raise HTTPException(409, "Cluster has no computers")

    for computer_id in computer_ids:
        computer = db.computers.find_one({"_id": computer_id})
        if script["_id"] not in computer["id_script"]:
            raise HTTPException(409, "Script not installed on all target computers")

    document = {
        "id_user": get_maintainer_id(user),
        "id_script": script["_id"],
        "target": {
            "id": target["_id"],
            "type": body.target.type,
            "tip": executor_tip,
        },
        "date": datetime.now(timezone.utc),
        "state": "pending",
        "notification": False,
    }
    result = db.tasks.insert_one(document)
    task_id = str(result.inserted_id)

    if executor_available():
        try:
            reply = send_task(task_id)
            if reply.get("status") != "accepted":
                log.warning("executor rejected task %s: %s", task_id, reply.get("error"))
        except (OSError, ValueError) as error:
            log.warning("could not send task %s to the executor: %s", task_id, error)
    else:
        log.info("dummy mode: task %s saved but not sent, executor socket not available", task_id)
    

    response.headers["Location"] = task_status_url(task_id)

    return TaskAccepted(
        id=task_id,
        state="pending",
        links={
            "self": Link(href=task_status_url(task_id))
        }
    )