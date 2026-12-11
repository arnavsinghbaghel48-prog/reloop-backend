from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import RepairRequest, User
from app.schemas import RepairRequestCreate, RepairRequestResponse
from app.core.dependencies import get_current_user
from app.models import RepairRequest, User, Application
from app.schemas import RepairRequestCreate, RepairRequestResponse, ApplicationCreate
from app.models import RepairRequest, User, Application
from app.schemas import (
    RepairRequestCreate,
    RepairRequestResponse,
    ApplicationCreate,
    ApplicationResponse
)
from app.schemas import (
    RepairRequestCreate,
    RepairRequestResponse,
    ApplicationCreate,
    ApplicationResponse,
    SelectProviderRequest
)

router = APIRouter(prefix="/api/repairs", tags=["Repairs"])

@router.post(
    "",
    response_model=RepairRequestResponse,
    status_code=status.HTTP_201_CREATED
)
def create_repair(
    data: RepairRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can create repair requests."
        )

    new_repair = RepairRequest(
        user_id=current_user.id,
        item_name=data.item_name,
        category=data.category,
        description=data.description,
        location=data.location
    )

    db.add(new_repair)
    db.commit()
    db.refresh(new_repair)

    return new_repair

@router.get("/mine", response_model=list[RepairRequestResponse])
def get_my_repairs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can view their repair requests."
        )

    repairs = (
        db.query(RepairRequest)
        .filter(RepairRequest.user_id == current_user.id)
        .order_by(RepairRequest.created_at.desc())
        .all()
    )

    return repairs

@router.get("/{repair_id}", response_model=RepairRequestResponse)
def get_repair(
    repair_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    repair = db.query(RepairRequest).filter(
        RepairRequest.id == repair_id
    ).first()

    if not repair:
        raise HTTPException(
            status_code=404,
            detail="Repair request not found."
        )

    if current_user.role == "customer" and repair.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot access this repair request."
        )

    return repair

@router.post("/{repair_id}/cancel")
def cancel_repair(
    repair_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    repair = db.query(RepairRequest).filter(
        RepairRequest.id == repair_id
    ).first()

    if not repair:
        raise HTTPException(
            status_code=404,
            detail="Repair request not found."
        )

    if repair.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot cancel this repair request."
        )

    if repair.status != "open":
        raise HTTPException(
            status_code=400,
            detail="Only open repair requests can be cancelled."
        )

    repair.status = "cancelled"

    db.commit()
    db.refresh(repair)

    return {
        "message": "Repair request cancelled successfully.",
        "repair_id": repair.id,
        "status": repair.status
    }

@router.post("/{repair_id}/apply", status_code=201)
def apply_for_repair(
    repair_id: int,
    data: ApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Only providers can apply
    if current_user.role != "provider":
        raise HTTPException(status_code=403, detail="Only providers can apply.")

    # Find provider profile
    provider = current_user.provider

    # Find repair request
    repair = db.query(RepairRequest).filter(
        RepairRequest.id == repair_id
    ).first()

    if not repair:
        raise HTTPException(status_code=404, detail="Repair request not found.")

    # Only open requests accept applications
    if repair.status != "open":
        raise HTTPException(status_code=400, detail="This repair is not open.")

    # Provider cannot apply to their own request
    if repair.user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot apply to your own request.")

    # Prevent duplicate applications
    existing = db.query(Application).filter(
        Application.repair_request_id == repair_id,
        Application.provider_id == provider.id
    ).first()

    if existing:
        raise HTTPException(status_code=409, detail="You have already applied.")

    application = Application(
        repair_request_id=repair_id,
        provider_id=provider.id,
        proposed_price=data.proposed_price,
        estimated_days=data.estimated_days,
        message=data.message
    )

    db.add(application)
    db.commit()
    db.refresh(application)

    return {
        "message": "Application submitted successfully.",
        "application_id": application.id
    }

@router.get("/{repair_id}/applications", response_model=list[ApplicationResponse])
def get_repair_applications(
    repair_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can view applications."
        )

    repair = db.query(RepairRequest).filter(
        RepairRequest.id == repair_id
    ).first()

    if not repair:
        raise HTTPException(
            status_code=404,
            detail="Repair request not found."
        )

    if repair.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot view applications for this repair."
        )

    applications = (
        db.query(Application)
        .filter(Application.repair_request_id == repair_id)
        .order_by(Application.created_at.desc())
        .all()
    )

    return applications

@router.post("/{repair_id}/select-provider")
def select_provider(
    repair_id: int,
    data: SelectProviderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Only customers can select providers
    if current_user.role != "customer":
        raise HTTPException(status_code=403, detail="Only customers can select providers.")

    # Find repair request
    repair = db.query(RepairRequest).filter(
        RepairRequest.id == repair_id
    ).first()

    if not repair:
        raise HTTPException(status_code=404, detail="Repair request not found.")

    # Verify ownership
    if repair.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You do not own this repair.")

    # Repair must still be open
    if repair.status != "open":
        raise HTTPException(status_code=400, detail="Provider already selected or repair is not open.")

    # Find selected application
    application = db.query(Application).filter(
        Application.id == data.application_id,
        Application.repair_request_id == repair_id
    ).first()

    if not application:
        raise HTTPException(status_code=404, detail="Application not found for this repair.")

    # Select provider
    repair.selected_provider_id = application.provider_id
    repair.status = "provider_selected"

    # Accept selected application and reject others
    applications = db.query(Application).filter(
        Application.repair_request_id == repair_id
    ).all()

    for app in applications:
        if app.id == application.id:
            app.status = "accepted"
        else:
            app.status = "rejected"

    db.commit()
    db.refresh(repair)

    return {
        "message": "Provider selected successfully.",
        "repair_id": repair.id,
        "selected_provider_id": repair.selected_provider_id,
        "status": repair.status
    }