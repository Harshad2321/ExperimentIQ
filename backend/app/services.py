from datetime import UTC, datetime

import pandas as pd
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.ingest import EXPERIMENT_NAME
from app.models import (
    ComputedResult,
    ConversionOutcome,
    CustomerAssignment,
    Experiment,
)
from app.recommendations import build_recommendation
from app.schemas import (
    RecommendationResponse,
    SegmentsResponse,
    SummaryResponse,
    UpliftResponse,
)
from app.stats import compute_segment_breakdown, compute_summary
from app.uplift import fit_and_evaluate_t_learner

SEGMENT_DIMENSIONS = [
    "channel",
    "customer_type",
    "history_segment",
    "previous_purchase_behavior",
    "recency_group",
]


def get_primary_experiment(db: Session, experiment_id: int | None = None) -> Experiment:
    """Fetch the requested experiment or default to the primary Hillstrom experiment."""
    if experiment_id is not None:
        exp = db.execute(
            select(Experiment).where(Experiment.id == experiment_id)
        ).scalar_one_or_none()
    else:
        exp = db.execute(
            select(Experiment).where(Experiment.name == EXPERIMENT_NAME)
        ).scalar_one_or_none()
    if exp is None:
        raise HTTPException(status_code=404, detail="Experiment not found or not initialized.")
    return exp


def load_experiment_dataframe(db: Session, experiment_id: int) -> pd.DataFrame:
    """Load joined customer assignments and conversion outcomes into a DataFrame."""
    query = (
        select(
            CustomerAssignment.customer_id,
            CustomerAssignment.variant,
            CustomerAssignment.raw_segment,
            CustomerAssignment.recency,
            CustomerAssignment.recency_group,
            CustomerAssignment.history_segment,
            CustomerAssignment.history,
            CustomerAssignment.mens_history,
            CustomerAssignment.womens_history,
            CustomerAssignment.previous_purchase_behavior,
            CustomerAssignment.zip_code,
            CustomerAssignment.newbie,
            CustomerAssignment.customer_type,
            CustomerAssignment.channel,
            ConversionOutcome.visit,
            ConversionOutcome.converted,
            ConversionOutcome.spend,
        )
        .join(
            ConversionOutcome,
            ConversionOutcome.assignment_id == CustomerAssignment.id,
        )
        .where(CustomerAssignment.experiment_id == experiment_id)
    )

    rows = db.execute(query).all()
    if not rows:
        return pd.DataFrame()

    return pd.DataFrame(
        rows,
        columns=[
            "customer_id",
            "variant",
            "raw_segment",
            "recency",
            "recency_group",
            "history_segment",
            "history",
            "mens_history",
            "womens_history",
            "previous_purchase_behavior",
            "zip_code",
            "newbie",
            "customer_type",
            "channel",
            "visit",
            "converted",
            "spend",
        ],
    )


def compute_and_cache_all(
    db: Session, exp: Experiment
) -> tuple[SummaryResponse, SegmentsResponse, UpliftResponse, RecommendationResponse]:
    """Compute summary, segments, uplift, and recommendation and persist to ComputedResult."""
    df = load_experiment_dataframe(db, exp.id)
    if df.empty:
        raise HTTPException(status_code=404, detail="No assignment records found for experiment.")

    summary = compute_summary(
        df=df,
        experiment_id=exp.id,
        experiment_name=exp.name,
        dataset_source=exp.dataset_source,
        control_label=exp.control_label,
        treatment_label=exp.treatment_label,
        expected_treatment_ratio=exp.expected_treatment_ratio,
        alpha=settings.alpha,
        target_power=settings.target_power,
        practical_lift_threshold=settings.practical_lift_threshold,
    )

    segment_results = compute_segment_breakdown(
        df=df,
        dimensions=SEGMENT_DIMENSIONS,
        alpha=settings.alpha,
        min_segment_sample_size=settings.min_segment_sample_size,
    )
    segments_resp = SegmentsResponse(
        experiment_name=exp.name,
        dimensions=SEGMENT_DIMENSIONS,
        min_segment_sample_size=settings.min_segment_sample_size,
        segments=segment_results,
    )

    _, uplift_eval, segment_uplift = fit_and_evaluate_t_learner(
        df=df,
        segment_dimensions=SEGMENT_DIMENSIONS,
    )
    uplift_resp = UpliftResponse(
        experiment_name=exp.name,
        evaluation=uplift_eval,
        segment_uplift=segment_uplift,
    )

    recommendation_resp = build_recommendation(
        summary=summary,
        segments=segment_results,
    )

    now = datetime.now(UTC)
    for r_type, payload in [
        ("summary", summary.model_dump_json()),
        ("segments", segments_resp.model_dump_json()),
        ("uplift", uplift_resp.model_dump_json()),
        ("recommendation", recommendation_resp.model_dump_json()),
    ]:
        existing = db.execute(
            select(ComputedResult).where(
                ComputedResult.experiment_id == exp.id,
                ComputedResult.result_type == r_type,
            )
        ).scalar_one_or_none()
        if existing is None:
            db.add(
                ComputedResult(
                    experiment_id=exp.id,
                    result_type=r_type,
                    payload_json=payload,
                    computed_at=now,
                )
            )
        else:
            existing.payload_json = payload
            existing.computed_at = now
    db.commit()
    return summary, segments_resp, uplift_resp, recommendation_resp


def get_cached_payload(db: Session, exp: Experiment, result_type: str) -> str:
    """Return cached JSON payload for result_type, computing all if missing."""
    cached = db.execute(
        select(ComputedResult).where(
            ComputedResult.experiment_id == exp.id,
            ComputedResult.result_type == result_type,
        )
    ).scalar_one_or_none()
    if cached is not None:
        return cached.payload_json

    summary, segments, uplift, rec = compute_and_cache_all(db, exp)
    mapping = {
        "summary": summary.model_dump_json(),
        "segments": segments.model_dump_json(),
        "uplift": uplift.model_dump_json(),
        "recommendation": rec.model_dump_json(),
    }
    return mapping[result_type]
