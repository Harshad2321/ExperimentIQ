from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.recommendations import build_recommendation
from app.schemas import (
    RecommendationResponse,
    SegmentsResponse,
    SummaryResponse,
    UpliftResponse,
)
from app.services import (
    compute_and_cache_all,
    get_cached_payload,
    get_primary_experiment,
    load_experiment_dataframe,
)
from app.stats import compute_summary

router = APIRouter(prefix="/results", tags=["results"])


@router.get("/summary", response_model=SummaryResponse)
def get_results_summary(
    experiment_id: int | None = Query(default=None),
    expected_treatment_ratio: float | None = Query(
        default=None,
        gt=0.0,
        lt=1.0,
        description="Optional override for expected treatment allocation ratio in SRM check.",
    ),
    db: Session = Depends(get_db),
) -> SummaryResponse:
    """Return overall conversion rates, lift, 95% CI, z-test/chi-square, SRM, power, and MDE."""
    exp = get_primary_experiment(db, experiment_id)

    if (
        expected_treatment_ratio is not None
        and abs(expected_treatment_ratio - exp.expected_treatment_ratio) > 1e-6
    ):
        df = load_experiment_dataframe(db, exp.id)
        return compute_summary(
            df=df,
            experiment_id=exp.id,
            experiment_name=exp.name,
            dataset_source=exp.dataset_source,
            control_label=exp.control_label,
            treatment_label=exp.treatment_label,
            expected_treatment_ratio=expected_treatment_ratio,
            alpha=settings.alpha,
            target_power=settings.target_power,
            practical_lift_threshold=settings.practical_lift_threshold,
        )

    payload = get_cached_payload(db, exp, "summary")
    return SummaryResponse.model_validate_json(payload)


@router.get("/segments", response_model=SegmentsResponse)
def get_results_segments(
    experiment_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> SegmentsResponse:
    """Return segment-level statistical breakdown across channel, customer type, history, and recency."""
    exp = get_primary_experiment(db, experiment_id)
    payload = get_cached_payload(db, exp, "segments")
    return SegmentsResponse.model_validate_json(payload)


@router.get("/uplift", response_model=UpliftResponse)
def get_results_uplift(
    experiment_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> UpliftResponse:
    """Return T-learner heterogeneous uplift estimates and held-out evaluation metrics."""
    exp = get_primary_experiment(db, experiment_id)
    payload = get_cached_payload(db, exp, "uplift")
    return UpliftResponse.model_validate_json(payload)


@router.get("/recommendation", response_model=RecommendationResponse)
def get_results_recommendation(
    experiment_id: int | None = Query(default=None),
    expected_treatment_ratio: float | None = Query(default=None, gt=0.0, lt=1.0),
    db: Session = Depends(get_db),
) -> RecommendationResponse:
    """Return business recommendation derived from statistical significance, SRM, and segment evidence."""
    exp = get_primary_experiment(db, experiment_id)
    if (
        expected_treatment_ratio is not None
        and abs(expected_treatment_ratio - exp.expected_treatment_ratio) > 1e-6
    ):
        summary = get_results_summary(
            experiment_id=exp.id,
            expected_treatment_ratio=expected_treatment_ratio,
            db=db,
        )
        segments = get_results_segments(experiment_id=exp.id, db=db)
        return build_recommendation(summary=summary, segments=segments.segments)

    payload = get_cached_payload(db, exp, "recommendation")
    return RecommendationResponse.model_validate_json(payload)


@router.post("/refresh", response_model=SummaryResponse)
def refresh_analysis(
    experiment_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> SummaryResponse:
    """Recompute and cache all statistical, segment, uplift, and recommendation results."""
    exp = get_primary_experiment(db, experiment_id)
    summary, _, _, _ = compute_and_cache_all(db, exp)
    return summary
