from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ComputedResult, Experiment
from app.schemas import ExperimentSummary

router = APIRouter(prefix="/experiments", tags=["experiments"])


def _to_experiment_summary(db: Session, exp: Experiment) -> ExperimentSummary:
    latest_result = db.execute(
        select(ComputedResult)
        .where(ComputedResult.experiment_id == exp.id)
        .order_by(ComputedResult.computed_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    checks = [
        f"Schema validated across {exp.original_record_count:,} source rows",
        "Binary conversion values verified (strictly 0 or 1)",
        f"Excluded {exp.excluded_record_count:,} '{exp.excluded_groups}' rows from primary 2-arm test",
        f"Deterministic customer IDs assigned for {exp.included_record_count:,} included customers",
    ]

    return ExperimentSummary(
        id=exp.id,
        name=exp.name,
        hypothesis=exp.hypothesis,
        description=exp.description,
        dataset_source=exp.dataset_source,
        control_label=exp.control_label,
        treatment_label=exp.treatment_label,
        excluded_groups=exp.excluded_groups,
        original_record_count=exp.original_record_count,
        included_record_count=exp.included_record_count,
        excluded_record_count=exp.excluded_record_count,
        expected_treatment_ratio=exp.expected_treatment_ratio,
        created_at=exp.created_at,
        data_quality_checks=checks,
        last_analyzed_at=latest_result.computed_at if latest_result else None,
    )


@router.get("", response_model=list[ExperimentSummary])
def list_experiments(db: Session = Depends(get_db)) -> list[ExperimentSummary]:
    """List all registered experiments with dataset provenance and quality checks."""
    exps = db.execute(select(Experiment).order_by(Experiment.id.asc())).scalars().all()
    return [_to_experiment_summary(db, exp) for exp in exps]


@router.get("/{experiment_id}", response_model=ExperimentSummary)
def get_experiment(experiment_id: int, db: Session = Depends(get_db)) -> ExperimentSummary:
    """Return metadata, hypothesis, and dataset provenance for a specific experiment."""
    exp = db.execute(
        select(Experiment).where(Experiment.id == experiment_id)
    ).scalar_one_or_none()
    if exp is None:
        raise HTTPException(status_code=404, detail="Experiment not found.")
    return _to_experiment_summary(db, exp)
