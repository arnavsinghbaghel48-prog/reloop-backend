from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import RepairRequest, User
from app.schemas import RepairRequestResponse
from app.core.dependencies import get_current_user
from app.models import RepairRequest, User, Application
from app.schemas import RepairRequestResponse, ApplicationResponse

router = APIRouter(
    prefix="/api/provider",
    tags=["Provider"]
)

@router.get("/requests", response_model=list[RepairRequestResponse])
def get_available_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "provider":
        raise HTTPException(
            status_code=403,
            detail="Only providers can view available requests."
        )

    requests = (
        db.query(RepairRequest)
        .filter(RepairRequest.status == "open")
        .order_by(RepairRequest.created_at.desc())
        .all()
    )

    return requests

@router.get("/applications", response_model=list[ApplicationResponse])
def get_my_applications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "provider":
        raise HTTPException(
            status_code=403,
            detail="Only providers can view applications."
        )

    provider = current_user.provider

    applications = (
        db.query(Application)
        .filter(Application.provider_id == provider.id)
        .order_by(Application.created_at.desc())
        .all()
    )

    return applications

@router.get("/jobs", response_model=list[RepairRequestResponse])
def get_my_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "provider":
        raise HTTPException(
            status_code=403,
            detail="Only providers can view their jobs."
        )

    provider = current_user.provider

    jobs = (
        db.query(RepairRequest)
        .filter(
            RepairRequest.selected_provider_id == provider.id
        )
        .order_by(RepairRequest.created_at.desc())
        .all()
    )

    return jobs

@router.post("/jobs/{repair_id}/start")
def start_repair(
    repair_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "provider":
        raise HTTPException(status_code=403, detail="Only providers can start repairs.")

    provider = current_user.provider

    repair = db.query(RepairRequest).filter(
        RepairRequest.id == repair_id
    ).first()

    if not repair:
        raise HTTPException(status_code=404, detail="Repair not found.")

    if repair.selected_provider_id != provider.id:
        raise HTTPException(status_code=403, detail="This repair is not assigned to you.")

    if repair.status != "provider_selected":
        raise HTTPException(status_code=400, detail="Repair cannot be started.")

    repair.status = "in_progress"

    db.commit()
    db.refresh(repair)

    return {
        "message": "Repair started successfully.",
        "repair_id": repair.id,
        "status": repair.status
    }

@router.post("/jobs/{repair_id}/complete")
def complete_repair(
    repair_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "provider":
        raise HTTPException(status_code=403, detail="Only providers can complete repairs.")

    provider = current_user.provider

    repair = db.query(RepairRequest).filter(
        RepairRequest.id == repair_id
    ).first()

    if not repair:
        raise HTTPException(status_code=404, detail="Repair not found.")

    if repair.selected_provider_id != provider.id:
        raise HTTPException(status_code=403, detail="This repair is not assigned to you.")

    if repair.status != "in_progress":
        raise HTTPException(status_code=400, detail="Repair is not in progress.")

    repair.status = "completed"

    db.commit()
    db.refresh(repair)

    return {
        "message": "Repair completed successfully.",
        "repair_id": repair.id,
        "status": repair.status
    }