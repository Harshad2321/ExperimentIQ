import io

import pandas as pd
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import settings
from app.recommendations import build_recommendation
from app.schemas import SegmentsResponse, SimulateResponse
from app.stats import compute_segment_breakdown, compute_summary

router = APIRouter(tags=["simulate"])

OPTIONAL_SIM_DIMENSIONS = ["channel", "customer_type", "history_segment"]


def _normalize_variant(val: str) -> str | None:
    s = str(val).strip().lower()
    if s in {"control", "no e-mail", "no email", "psa", "0", "false", "a"}:
        return "control"
    if s in {"treatment", "mens e-mail", "womens e-mail", "ad", "1", "true", "b"}:
        return "treatment"
    return None


@router.post("/simulate", response_model=SimulateResponse)
async def simulate_csv_experiment(
    file: UploadFile = File(...),
    expected_treatment_ratio: float = Form(default=0.5),
) -> SimulateResponse:
    """
    Analyze an uploaded custom A/B test CSV without modifying the persisted Hillstrom experiment.

    Required columns: variant, converted
    Optional segmentation columns: channel, customer_type, history_segment
    """
    if not (0.0 < expected_treatment_ratio < 1.0):
        raise HTTPException(
            status_code=422, detail="expected_treatment_ratio must be strictly between 0 and 1."
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")

    try:
        df = pd.read_csv(io.BytesIO(raw_bytes))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {exc}") from exc

    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    if "variant" not in df.columns or "converted" not in df.columns:
        raise HTTPException(
            status_code=400,
            detail="CSV must include 'variant' and 'converted' columns.",
        )

    df["variant"] = df["variant"].map(_normalize_variant)
    df = df.dropna(subset=["variant", "converted"]).copy()
    if df.empty:
        raise HTTPException(
            status_code=400,
            detail="No valid control/treatment rows found in uploaded CSV.",
        )

    if df["converted"].dtype == object or pd.api.types.is_string_dtype(df["converted"]):
        mapped_conv = (
            df["converted"]
            .astype(str)
            .str.strip()
            .str.lower()
            .map({"1": True, "true": True, "yes": True, "0": False, "false": False, "no": False})
        )
        if mapped_conv.isna().any():
            raise HTTPException(
                status_code=400,
                detail="Column 'converted' must contain binary values (0/1 or true/false).",
            )
        df["converted"] = mapped_conv.astype(bool)
    else:
        conv_num = pd.to_numeric(df["converted"], errors="coerce")
        if conv_num.isna().any() or not set(conv_num.unique()).issubset({0, 1}):
            raise HTTPException(
                status_code=400,
                detail="Column 'converted' must contain binary values (0 or 1).",
            )
        df["converted"] = conv_num.astype(int).astype(bool)

    if "spend" in df.columns:
        df["spend"] = pd.to_numeric(df["spend"], errors="coerce").fillna(0.0).astype(float)
    else:
        df["spend"] = 0.0

    filename = file.filename or "uploaded_simulation.csv"
    summary = compute_summary(
        df=df,
        experiment_id=0,
        experiment_name=f"simulation:{filename}",
        dataset_source=f"Uploaded CSV ({filename})",
        control_label="control",
        treatment_label="treatment",
        expected_treatment_ratio=expected_treatment_ratio,
        alpha=settings.alpha,
        target_power=settings.target_power,
        practical_lift_threshold=settings.practical_lift_threshold,
    )

    available_dims = [d for d in OPTIONAL_SIM_DIMENSIONS if d in df.columns]
    segment_results = compute_segment_breakdown(
        df=df,
        dimensions=available_dims,
        alpha=settings.alpha,
        min_segment_sample_size=min(50, max(20, len(df) // 20)),
    )
    segments_resp = SegmentsResponse(
        experiment_name=summary.experiment_name,
        dimensions=available_dims,
        min_segment_sample_size=min(50, max(20, len(df) // 20)),
        segments=segment_results,
    )
    recommendation = build_recommendation(summary=summary, segments=segment_results)

    return SimulateResponse(
        filename=filename,
        rows_processed=len(df),
        summary=summary,
        segments=segments_resp,
        recommendation=recommendation,
    )
