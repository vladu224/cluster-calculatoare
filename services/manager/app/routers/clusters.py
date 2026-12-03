import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.links import cluster_url, clusters_url, computer_url
from app.models import Cluster, Computer
from app.schemas import ClusterComputerOut, ClusterComputersAdd, ClusterDetail, ClusterIn, ClusterList, ClusterOut, Link
from app.security import CurrentUser, require_admin
from app.pagination import PageParams, page_params, fetch_page, total_pages

router = APIRouter(prefix="/clusters", tags=["clusters"])


def cluster_links(cluster: Cluster) -> dict[str, Link]:
    return {
        "self": Link(href=cluster_url(cluster.id)),
        "parent": Link(href=clusters_url()),
    }


def to_cluster_out(cluster: Cluster) -> ClusterOut:
    return ClusterOut(
        id=cluster.id,
        name=cluster.name,
        description=cluster.description,
        created_at=cluster.created_at,
        links=cluster_links(cluster),
    )


def to_cluster_detail(cluster: Cluster) -> ClusterDetail:
    computers = [
        ClusterComputerOut(
            id=computer.id,
            name=computer.name,
            hostname=computer.hostname,
            status=computer.status,
            links={"self": Link(href=computer_url(computer.id))},
        )
        for computer in cluster.computers
    ]
    return ClusterDetail(
        id=cluster.id,
        name=cluster.name,
        description=cluster.description,
        created_at=cluster.created_at,
        links=cluster_links(cluster),
        computers=computers,
    )


def get_cluster_or_404(db: Session, cluster_id: uuid.UUID) -> Cluster:
    cluster = db.get(Cluster, cluster_id)
    if cluster is None:
        raise HTTPException(status_code=404, detail="Cluster not found")
    return cluster


def find_by_name(db: Session, name: str) -> Cluster | None:
    return db.scalar(select(Cluster).where(Cluster.name == name))


@router.get("", response_model=ClusterList)
def list_clusters(
    params: PageParams = Depends(page_params),
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    query = select(Cluster).order_by(Cluster.name)
    clusters, total = fetch_page(db, query, params)

    return ClusterList(
        items=[to_cluster_out(cluster) for cluster in clusters],
        page=params.page,
        items_per_page=params.items_per_page,
        total_items=total,
        total_pages=total_pages(total, params.items_per_page),
        links={"self": Link(href=clusters_url())},
    )


@router.post("", response_model=ClusterOut, status_code=201)
def create_cluster(
    body: ClusterIn,
    response: Response,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if find_by_name(db, body.name) is not None:
        raise HTTPException(status_code=409, detail="Cluster name already in use")

    cluster = Cluster(name=body.name, description=body.description)
    db.add(cluster)
    db.commit()
    db.refresh(cluster)

    response.headers["Location"] = cluster_url(cluster.id)
    return to_cluster_out(cluster)


@router.get("/{cluster_id}", response_model=ClusterDetail)
def get_cluster(cluster_id: uuid.UUID, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    return to_cluster_detail(get_cluster_or_404(db, cluster_id))


@router.put("/{cluster_id}", status_code=204)
def replace_cluster(
    cluster_id: uuid.UUID,
    body: ClusterIn,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cluster = get_cluster_or_404(db, cluster_id)

    same_name = find_by_name(db, body.name)
    if same_name is not None and same_name.id != cluster.id:
        raise HTTPException(status_code=409, detail="Cluster name already in use")

    cluster.name = body.name
    cluster.description = body.description
    db.commit()
    return Response(status_code=204)


@router.delete("/{cluster_id}", status_code=204)
def delete_cluster(cluster_id: uuid.UUID, admin: CurrentUser = Depends(require_admin), db: Session = Depends(get_db)):
    cluster = get_cluster_or_404(db, cluster_id)
    db.delete(cluster)
    db.commit()
    return Response(status_code=204)


@router.post("/{cluster_id}/computers", response_model=ClusterDetail)
def add_computers(
    cluster_id: uuid.UUID,
    body: ClusterComputersAdd,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cluster = get_cluster_or_404(db, cluster_id)

    for computer_id in body.computer_ids:
        computer = db.get(Computer, computer_id)
        if computer is None:
            raise HTTPException(status_code=404, detail=f"Computer {computer_id} not found")
        if computer not in cluster.computers:
            cluster.computers.append(computer)

    db.commit()
    db.refresh(cluster)
    return to_cluster_detail(cluster)


@router.delete("/{cluster_id}/computers/{computer_id}", response_model=ClusterDetail)
def remove_computer(
    cluster_id: uuid.UUID,
    computer_id: uuid.UUID,
    admin: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db),
):
    cluster = get_cluster_or_404(db, cluster_id)

    computer = db.get(Computer, computer_id)
    if computer is None or computer not in cluster.computers:
        raise HTTPException(status_code=404, detail="Computer is not in this cluster")

    cluster.computers.remove(computer)
    db.commit()
    db.refresh(cluster)
    return to_cluster_detail(cluster)