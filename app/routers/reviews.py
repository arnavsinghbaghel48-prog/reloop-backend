from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.repair_request import RepairRequest
from app.models.review import Review
from app.schemas import ReviewCreate, ReviewResponse


router = APIRouter(
    prefix="/api/reviews",
    tags=["Reviews"]
)


@router.post("/", response_model=ReviewResponse, status_code=201)
def create_review(
    review_data: ReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Only customers can submit reviews
    if current_user.role != "customer":
        raise HTTPException(
            status_code=403,
            detail="Only customers can submit reviews."
        )

    # Find the repair
    repair = db.query(RepairRequest).filter(
        RepairRequest.id == review_data.repair_request_id
    ).first()

    if not repair:
        raise HTTPException(status_code=404, detail="Repair not found.")

    # Check ownership
    if repair.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot review someone else's repair."
        )

    # Check completion
    if repair.status != "completed":
        raise HTTPException(
            status_code=400,
            detail="You can only review completed repairs."
        )

    # Check whether a provider was selected
    if not repair.selected_provider_id:
        raise HTTPException(
            status_code=400,
            detail="No provider was selected for this repair."
        )

    # Prevent duplicate reviews
    existing_review = db.query(Review).filter(
        Review.repair_request_id == repair.id
    ).first()

    if existing_review:
        raise HTTPException(
            status_code=400,
            detail="You have already reviewed this repair."
        )

    # Create the review
    new_review = Review(
        repair_request_id=repair.id,
        provider_id=repair.selected_provider_id,
        rating=review_data.rating,
        comment=review_data.comment
    )

    db.add(new_review)
    db.commit()
    db.refresh(new_review)

    return new_review