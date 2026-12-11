from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Provider
from app.schemas import SignupRequest, SignupResponse
from app.core.security import hash_password
from app.schemas import LoginRequest, LoginResponse
from app.core.security import verify_password, create_access_token
from app.schemas import UserResponse
from app.core.dependencies import get_current_user

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


@router.post(
    "/signup",
    response_model=SignupResponse,
    status_code=status.HTTP_201_CREATED
)
def signup(
    data: SignupRequest,
    db: Session = Depends(get_db)
):

    # Check whether email already exists
    existing_user = db.query(User).filter(
        User.email == data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered."
        )

    # Create user object
    new_user = User(
        name=data.name.strip(),
        email=data.email,
        password_hash=hash_password(data.password),
        role=data.role
    )

    db.add(new_user)

    try:
        db.flush()

        # Create provider profile if role is provider
        if data.role == "provider":

            new_provider = Provider(
                user_id=new_user.id,
                experience_years=data.experience_years,
                description=data.description.strip(),
                service_location=data.service_location.strip()
            )

            db.add(new_provider)

        db.commit()
        db.refresh(new_user)

    except Exception:
        db.rollback()
        raise

    return {
        "id": new_user.id,
        "name": new_user.name,
        "email": new_user.email,
        "role": new_user.role,
        "message": "Registration successful."
    }

@router.post("/login", response_model=LoginResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):

    # Find user by email
    user = db.query(User).filter(User.email == data.email).first()

    # Check whether user exists
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    # Verify entered password against stored hash
    if not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    # Check whether account is active
    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Account is inactive."
        )

    # Generate JWT token
    access_token = create_access_token(
        user_id=user.id,
        role=user.role
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "message": "Login successful."
    }

@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user