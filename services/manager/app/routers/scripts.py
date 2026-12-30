from pathlib import Path

from bson import ObjectId
from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile

from app.config import settings
from app.database import db, to_object_id
from app.dependencies import require_multipart
from app.links import script_url, scripts_url
from app.pagination import PageParams, fetch_page, page_links, page_params, total_pages
from app.schemas import Link, ScriptList, ScriptOut
from app.security import get_current_user, require_admin


router = APIRouter(
    prefix="/scripts",
    tags=["scripts"],
    responses={
        401: {"description": "Missing or invalid token"},
        403: {"description": "Administrator role required"},
    }
)


def to_script_out(script: dict) -> ScriptOut:
    return ScriptOut(
        id=str(script["_id"]),
        name=script["name"],
        store_path=script["store_path"],
        store_comp=script["store_comp"],
        is_active=script.get("is_active", False),
        links={
            "self": Link(href=script_url(str(script["_id"]))),
            "parent": Link(href=scripts_url()),
        }
    )


def get_script_or_404(script_id: str) -> dict:
    object_id = to_object_id(script_id)
    if object_id is None:
        raise HTTPException(404, "Invalid ID")

    script = db.scripts.find_one({"_id": object_id})
    if script is None:
        raise HTTPException(404, "Script not found")

    return script


def check_store_comp_correct_layout(store_comp: str) -> None:
    if not store_comp.startswith("/"):
        raise HTTPException(422, "store_comp must be an absolute path")


def save_file(script_id: ObjectId, file: UploadFile) -> str:
    file_name = f"{script_id}_{Path(file.filename).name}"
    store_path = str(Path(settings.scripts_dir) / file_name)

    with open(store_path, "wb") as output:
        output.write(file.file.read())

    return store_path


def delete_file(store_path: str) -> None:
    Path(store_path).unlink(missing_ok=True)


@router.get(
    "",
    response_model=ScriptList,
    dependencies=[Depends(get_current_user)]
)
def list_scripts(
    params: PageParams = Depends(page_params),
):    
    scripts, total = fetch_page(db.scripts, {}, params)

    items = []
    for script in scripts:
        items.append(to_script_out(script))

    return ScriptList(
        items=items,
        page=params.page,
        items_per_page=params.items_per_page,
        total_items=total,
        total_pages=total_pages(total, params.items_per_page),
        links=page_links(scripts_url(), params, total)
    )


@router.post(
    "",
    status_code=201,
    response_model=ScriptOut,
    dependencies=[Depends(require_admin), Depends(require_multipart)],
    responses={
        415: {"description": "Content-Type must be multipart/form-data"}
    },
)
def create_script(
    response: Response,
    name: str = Form(min_length=1),
    store_comp: str = Form(),
    is_active: bool = Form(False),
    file: UploadFile = File()
):
    check_store_comp_correct_layout(store_comp)
    
    script_id = ObjectId()
    store_path = save_file(script_id, file)

    document = {
        "_id": script_id,
        "name": name,
        "store_path": store_path,
        "store_comp": store_comp,
        "is_active": is_active,
    }
    db.scripts.insert_one(document)

    response.headers["Location"] = script_url(str(script_id))
    return to_script_out(document)


@router.get(
    "/{script_id}",
    response_model=ScriptOut,
    dependencies=[Depends(get_current_user)],
    responses={
        404: {"description": "Script not found"}
    }
)
def get_script(script_id: str):
    script = get_script_or_404(script_id)
    return to_script_out(script)


@router.put(
    "/{script_id}",
    dependencies=[Depends(require_admin), Depends(require_multipart)],
    responses={
        201: {"description": "Script created"},
        204: {"description": "Script replaced"},
        415: {"description": "Content-Type must be multipart/form-data"},
    }
)
def replace_script(
    script_id: str,
    name: str = Form(min_length=1),
    store_comp: str = Form(),
    is_active: bool = Form(False),
    file: UploadFile = File(),
):
    object_id = to_object_id(script_id)
    if object_id is None:
        raise HTTPException(422, "Invalid script id")

    check_store_comp_correct_layout(store_comp)

    existing = db.scripts.find_one({"_id": object_id})
    if existing is not None:
        delete_file(existing["store_path"])

    store_path = save_file(object_id, file)

    document = {
        "name": name,
        "store_path": store_path,
        "store_comp": store_comp,
        "is_active": is_active
    }
    db.scripts.replace_one({"_id": object_id}, document, upsert=True)

    if existing is None:
        return Response(status_code=201, headers={"Location": script_url(script_id)})
    return Response(status_code=204)


@router.delete(
    "/{script_id}",
    status_code=204,
    dependencies=[Depends(require_admin)],
    responses={
        404: {"description": "Script not found"}
    }
)
def delete_script(script_id: str):
    script = get_script_or_404(script_id)

    db.scripts.delete_one({"_id": script["_id"]})
    db.computers.update_many({"id_script": script["_id"]}, {"$pull": {"id_script": script["_id"]}})
    delete_file(script["store_path"])

    return Response(status_code=204)