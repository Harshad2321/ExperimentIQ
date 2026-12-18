from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.ingest import seed_database
from app.models import ComputedResult
from app.routers import experiments, health, results, simulate
from app.services import compute_and_cache_all


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema, seed real Hillstrom dataset, and precompute results."""
    Base.metadata.create_all(bind=engine)
    if settings.auto_ingest_on_startup:
        db = SessionLocal()
        try:
            exp = seed_database(db)
            cached = (
                db.execute(
                    select(ComputedResult).where(ComputedResult.experiment_id == exp.id)
                )
                .scalars()
                .all()
            )
            if len(cached) < 4:
                compute_and_cache_all(db, exp)
        finally:
            db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "Production-style Marketing A/B Testing & Causal Analytics API with hypothesis testing, "
        "SRM detection, power/MDE analysis, T-learner uplift modeling, and decision recommendations."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(experiments.router)
app.include_router(results.router)
app.include_router(simulate.router)
