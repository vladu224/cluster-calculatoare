import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Station
from app.schemas import StationCreate, StationOut, StationUpdate
from app.security import CurrentUser, require_admin

router = APIRouter(prefix="/stations", tags=["stations"])


def get_station_or_404(db: Session, station_id: uuid.UUID) -> Station:
    station = db.get(Station, station_id)
    if station is None:
        raise HTTPException(status_code=404, detail="Station not found")
    return station

def ensure_name_available(db: Session, name: str) -> None:
    if db.scalar(select(Station).where(Station.name == name)) is not None:
        raise HTTPException(status_code=409, detail="Station name already in use")


@router.get("", response_model=list[StationOut])
def list_stations(admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return db.scalars(select(Station).order_by(Station.name)).all()


@router.post("", response_model=StationOut, status_code=201)
def create_station(body: StationCreate, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    ensure_name_available(db, body.name)
    station = Station(
        name=body.name,
        hostname=body.hostname,
        ssh_port=body.ssh_port,
        ssh_user=body.ssh_user,
    )
    db.add(station)
    db.commit()
    db.refresh(station)
    return station


@router.get("/{station_id}", response_model=StationOut)
def get_station(station_id: uuid.UUID, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return get_station_or_404(db, station_id)


@router.patch("/{station_id}", response_model=StationOut)
def update_station(
    station_id: uuid.UUID,
    body: StationUpdate,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
):
    station = get_station_or_404(db, station_id)

    if body.name is not None and body.name != station.name:
        ensure_name_available(db, body.name)
        station.name = body.name
    if body.hostname is not None:
        station.hostname = body.hostname
    if body.ssh_port is not None:
        station.ssh_port = body.ssh_port
    if body.ssh_user is not None:
        station.ssh_user = body.ssh_user

    db.commit()
    db.refresh(station)

    return station


@router.delete("/{station_id}", status_code=204)
def delete_station(
    station_id: uuid.UUID,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    station = get_station_or_404(db, station_id)
    db.delete(station)
    db.commit()
    return Response(status_code=204)