from fastapi import APIRouter, Depends
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.database import get_db
from app.ingest import EXPERIMENT_NAME
from app.models import Experiment
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Health check endpoint reporting database connectivity and seeded experiment counts."""
    db.execute(text("SELECT 1"))
    exp = db.execute(
        select(Experiment).where(Experiment.name == EXPERIMENT_NAME)
    ).scalar_one_or_none()
    return HealthResponse(
        status="ok",
        database="connected",
        experiment=exp.name if exp else None,
        included_users=exp.included_record_count if exp else 0,
        original_records=exp.original_record_count if exp else 0,
    )
