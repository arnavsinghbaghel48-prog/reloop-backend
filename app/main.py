from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.schemas import RepairRequestResponse
from app.routers.auth import router as auth_router
from app.routers.repairs import router as repairs_router
from app.routers.provider import router as provider_router
from app.routers.reviews import router as reviews_router


from app.database import get_db
from app.models import User, Provider, RepairRequest, RepairImage, Application, Review
app = FastAPI()
app.include_router(auth_router)
app.include_router(repairs_router)
app.include_router(provider_router)
app.include_router(reviews_router)
@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))

    return {
        "status": "healthy",
        "database": "connected"
    }

@app.get("/api/repairs", response_model=list[RepairRequestResponse])
def get_repairs(db: Session = Depends(get_db)):
    repairs = db.query(RepairRequest).all()
    return repairs