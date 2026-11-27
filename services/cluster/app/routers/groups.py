import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Group, Station
from app.schemas import GroupCreate, GroupDetail, GroupOut, GroupStationsAdd, GroupUpdate
from app.security import CurrentUser, require_admin

router = APIRouter(prefix="/groups", tags=["groups"])


def get_group_or_404(db: Session, group_id: uuid.UUID) -> Group:
    group = db.get(Group, group_id)
    if group is None:
        raise HTTPException(status_code=404, detail="Group not found")
    return group

def ensure_name_available(db: Session, name: str) -> None:
    existing = db.scalar(select(Group).where(Group.name == name))
    if existing is not None:
        raise HTTPException(status_code=409, detail="Group name already taken")


@router.get("", response_model=list[GroupOut])
def get_groups(admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    groups = db.scalars(select(Group).order_by(Group.name)).all()
    return groups


@router.post("", response_model=GroupOut, status_code=201)
def create_group(body: GroupCreate, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    ensure_name_available(db, body.name)

    group = Group(name=body.name, description=body.description)
    db.add(group)
    db.commit()
    db.refresh(group)

    return group


@router.get("/{group_id}", response_model=GroupDetail)
def get_group(group_id: uuid.UUID, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return get_group_or_404(db, group_id)


@router.patch("/{group_id}", response_model=GroupOut)
def update_group(
    group_id: uuid.UUID,
    body: GroupCreate,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    group = get_group_or_404(db, group_id)

    if body.name is not None and body.name != group.name:
        ensure_name_available(db, body.name)
        group.name = body.name

    if body.description is not None:
        group.description = body.description

    db.commit()
    db.refresh(group)
    return group


@router.delete("/{group_id}", status_code=204)
def delete_group(group_id: uuid.UUID, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    group = get_group_or_404(db, group_id)
    db.delete(group)
    db.commit()

    return Response(status_code=204)


@router.post("/{group_id}/stations", response_model=GroupDetail)
def add_stations(
    group_id: uuid.UUID,
    body: GroupStationsAdd,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
):
    group = get_group_or_404(db, group_id)

    for station_id in body.station_ids:
        station = db.get(Station, station_id)
        if station is None:
            raise HTTPException(status_code=404, detail=f"Station {station_id} not found")
        if station not in group.stations:
            group.stations.append(station)

    db.commit()
    db.refresh(group)

    return group


@router.delete("/{group_id}/stations/{station_id}", response_model=GroupDetail)
def remove_station(
    group_id: uuid.UUID,
    station_id: uuid.UUID,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    group = get_group_or_404(db, group_id)

    station = db.get(Station, station_id)
    if station is None or station not in group.stations:
        raise HTTPException(status_code=404, detail="Station is not in this group")

    group.stations.remove(station)
    db.commit()
    db.refresh(group)
    return group