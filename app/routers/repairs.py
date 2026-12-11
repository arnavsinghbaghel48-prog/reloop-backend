from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import RepairRequest, User
from app.schemas import RepairRequestCreate, RepairRequestResponse
from app.core.dependencies import get_current_user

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