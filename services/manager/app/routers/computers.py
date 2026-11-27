import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Computer
from app.schemas import ComputerIn, ComputerOut
from app.security import CurrentUser, require_admin

router = APIRouter(prefix="/computers", tags=["computers"])


def get_computer_or_404(db: Session, computer_id: uuid.UUID) -> Computer:
    computer = db.get(Computer, computer_id)
    if computer is None:
        raise HTTPException(status_code=404, detail="Computer not found")
    return computer


def ensure_name_free(db: Session, name: str, current_id: uuid.UUID | None = None) -> None:
    existing = db.scalar(select(Computer).where(Computer.name == name))
    if existing is not None and current_id != existing.id:
        raise HTTPException(status_code=409, detail="Computer name already in use")


@router.get("", response_model=list[ComputerOut])
def list_computers(
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return db.scalars(select(Computer).order_by(Computer.name)).all()


@router.post("", response_model=ComputerOut, status_code=201)
def create_computer(
    body: ComputerIn,
    response: Response,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    ensure_name_free(db, body.name)

    computer = Computer(
        name = body.name,
        hostname = body.hostname,
        ssh_port=body.ssh_port,
        ssh_user=body.ssh_user,
    )

    db.add(computer)
    db.commit()
    db.refresh(computer)

    response.headers["Location"] = f"/api/manager/computers/{computer.id}"
    return computer


@router.get("/{computer_id}", response_model=ComputerOut)
def get_computer(
    computer_id: uuid.UUID,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return get_computer_or_404(db, computer_id)


@router.put("/{computer_id}", response_model=ComputerOut)
def replace_computer(
    computer_id: uuid.UUID,
    body: ComputerIn,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    computer = get_computer_or_404(db, computer_id)
    ensure_name_free(db, body.name, computer.id)

    computer.name = body.name
    computer.hostname = body.hostname
    computer.ssh_user = body.ssh_user
    computer.ssh_port = body.ssh_port

    db.commit()

    return Response(status_code=204)


@router.delete("/{computer_id}", status_code=204)
def delete_computer(
    computer_id: uuid.UUID,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    computer = get_computer_or_404(db, computer_id)

    db.delete(computer)
    db.commit()

    return Response(status_code=204)