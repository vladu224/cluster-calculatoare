import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.links import computer_url, computers_url
from app.models import Computer
from app.schemas import ComputerIn, ComputerOut, ComputerList, Link
from app.security import CurrentUser, require_admin

router = APIRouter(prefix="/computers", tags=["computers"])


def to_computer_out(computer: Computer) -> ComputerOut:
    return ComputerOut(
        id=computer.id,
        name=computer.name,
        hostname=computer.hostname,
        ssh_port=computer.ssh_port,
        ssh_user=computer.ssh_user,
        status=computer.status,
        last_seen_at=computer.last_seen_at,
        created_at=computer.created_at,
        links={
            "self": Link(href=computer_url(computer.id)),
            "parent": Link(href=computers_url()),
        }
    )


def get_computer_or_404(db: Session, computer_id: uuid.UUID) -> Computer:
    computer = db.get(Computer, computer_id)
    if computer is None:
        raise HTTPException(status_code=404, detail="Computer not found")
    return computer


def find_by_name(db: Session, name: str) -> Computer | None:
    return db.scalar(select(Computer).where(Computer.name == name))


@router.get("", response_model=ComputerList)
def list_computers(
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    computers = db.scalars(select(Computer).order_by(Computer.name)).all()

    return ComputerList(
        items=[to_computer_out(computer) for computer in computers],
        links={"self": Link(href=computers_url())},
    )


@router.post("", response_model=ComputerOut, status_code=201)
def create_computer(
    body: ComputerIn,
    response: Response,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    if find_by_name(db, body.name) is not None:
        raise HTTPException(status_code=409, detail="Computer name already in use")

    computer = Computer(
        name = body.name,
        hostname = body.hostname,
        ssh_port=body.ssh_port,
        ssh_user=body.ssh_user,
    )

    db.add(computer)
    db.commit()
    db.refresh(computer)

    response.headers["Location"] = computer_url(computer.id)
    return to_computer_out(computer)


@router.get("/{computer_id}", response_model=ComputerOut)
def get_computer(
    computer_id: uuid.UUID,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return to_computer_out(get_computer_or_404(db, computer_id))


@router.put("/{computer_id}", status_code=204)
def replace_computer(
    computer_id: uuid.UUID,
    body: ComputerIn,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    computer = get_computer_or_404(db, computer_id)
    same_name = find_by_name(db, body.name)
    if same_name is not None and same_name.id != computer_id:
        raise HTTPException(status_code=409, detail="Computer name already in use")
    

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