import asyncio
import secrets

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect

from app.access import get_maintainer_id
from app.database import db
from app.links import task_url, notifications_session_url, notifications_ws_url
from app.schemas import Link, NotificationSession
from app.security import CurrentUser, require_maintainer


router = APIRouter(
    prefix="/notifications",
    tags=["notifications"],
    responses={
        401: {"description": "Missing or invalid token"},
        403: {"description": "Only a maintainer can receive notifications"},
    },
)

POLL_SECONDS = 2

sessions: dict[str, ObjectId] = {}
connections: dict[ObjectId, WebSocket] = {}


def list_unsent_tasks(maintainer_id: ObjectId) -> list[dict]:
    query = {
        "id_user": maintainer_id,
        "$or": [
            {"notification": False},
            {"notification": {"$exists": False}}
        ]
    }

    return list(db.tasks.find(query).sort("_id"))


def build_message(task: dict) -> dict:
    task_id = str(task["_id"])
    state = task.get("state", "pending")
    message = {
        "id": task_id,
        "state": state,
        "links": {
            "self": {"href": task_url(task_id)},
        },
    }
    if state == "finished":
        message["status"] = task.get("status")
    return message


def mark_as_sent(task: dict):
    db.tasks.update_one(
        {"_id": task["_id"], "state": task.get("state", "pending")},
        {"$set": {"notification": True}},
    )


async def close_old_connection(maintainer_id: ObjectId):
    old_websocket = connections.get(maintainer_id)
    if old_websocket is None:
        return

    try:
        await old_websocket.close()
    except RuntimeError:
        pass


async def send_unsent_tasks(websocket: WebSocket, maintainer_id: ObjectId):
    for task in list_unsent_tasks(maintainer_id):
        await websocket.send_json(build_message(task))
        mark_as_sent(task)


async def wait_for_next_poll(websocket: WebSocket):
    try:
        await asyncio.wait_for(websocket.receive_text(), timeout=POLL_SECONDS)
    except asyncio.TimeoutError:
        pass


@router.post(
    "/session",
    status_code=201,
    response_model=NotificationSession,
    description=(
        "Opens a notification session for a maintainer. "
        "Then connect to the WebSocket at links.websocket "
        "(ws://localhost:8080/api/status/notifications/ws?session_token=...). "
        "The session token works only once. "
        "For each new state of one of your tasks, the server sends {id, state, links.self}; "
        "when the state is finished, it also sends status."
    ),
    responses={
        404: {"description": "Maintainer has no document in the users collection"},
    },
)
def create_session(user: CurrentUser = Depends(require_maintainer)):
    maintainter_id = get_maintainer_id(user)
    if maintainter_id is None:
        raise HTTPException(404, "Maintainer has no document in the users collection, so no tasks to be notified about")

    session_token = secrets.token_urlsafe(32)
    sessions[session_token] = maintainter_id

    return NotificationSession(
        session_token=session_token,
        links={
            "self": Link(href=notifications_session_url()),
            "websocket": Link(href=notifications_ws_url(session_token)),
        }
    )


@router.websocket("/ws")
async def notifications_ws(
    websocket: WebSocket,
    session_token: str
):
    maintainer_id = sessions.pop(session_token, None)
    if maintainer_id is None:
        await websocket.close(code=1008)
        return

    await close_old_connection(maintainer_id)
    await websocket.accept()
    connections[maintainer_id] = websocket

    try:
        while True:
            await send_unsent_tasks(websocket, maintainer_id)
            await wait_for_next_poll(websocket)
    except WebSocketDisconnect:
        pass
    finally:
        if connections.get(maintainer_id) is websocket:
            del connections[maintainer_id]