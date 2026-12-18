import os
from pathlib import Path

import pandas as pd
from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import ConversionOutcome, CustomerAssignment, Experiment

EXPERIMENT_NAME = "hillstrom_mens_email_vs_no_email"
DATASET_SOURCE = (
    "Kevin Hillstrom — MineThatData E-Mail Analytics Data Mining Challenge (2008)"
)
REQUIRED_COLUMNS = {
    "recency",
    "history_segment",
    "history",
    "mens",
    "womens",
    "zip_code",
    "newbie",
    "channel",
    "segment",
    "conversion",
    "spend",
}


def derive_recency_group(recency: int) -> str:
    """Bucket months since last purchase into quarterly recency groups."""
    if recency <= 3:
        return "1-3 months"
    if recency <= 6:
        return "4-6 months"
    if recency <= 9:
        return "7-9 months"
    return "10-12 months"


def derive_previous_purchase_behavior(mens: int, womens: int) -> str:
    """Derive historical category purchase behavior from pre-treatment flags."""
    if mens == 1 and womens == 1:
        return "Both Mens & Womens"
    if mens == 1:
        return "Mens Only"
    if womens == 1:
        return "Womens Only"
    return "Neither"


def resolve_dataset_path(explicit_path: Path | None = None) -> Path:
    """Locate the Hillstrom CSV across configured, backend/data, or repo root paths."""
    if explicit_path is not None:
        if explicit_path.exists():
            return explicit_path
        raise FileNotFoundError(f"Dataset not found at explicit path: {explicit_path}")

    backend_dir = Path(__file__).resolve().parent.parent
    candidates = [
        Path(settings.dataset_path),
        backend_dir / "data" / "hillstrom.csv",
        backend_dir.parent
        / "Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv",
    ]
    for candidate in candidates:
        if candidate.exists() and candidate.stat().st_size > 0:
            return candidate
    raise FileNotFoundError(
        "Hillstrom dataset not found. Checked: " + ", ".join(str(c) for c in candidates)
    )


def load_and_prepare_hillstrom(csv_path: Path) -> tuple[pd.DataFrame, dict[str, int]]:
    """
    Validate, clean, and prepare the Hillstrom dataset for the primary experiment.

    Primary comparison:
      - Control: No E-Mail
      - Treatment: Mens E-Mail
      - Excluded: Womens E-Mail
    """
    raw_df = pd.read_csv(csv_path)
    raw_df.columns = [c.strip().lower().replace(" ", "_") for c in raw_df.columns]

    missing_cols = REQUIRED_COLUMNS - set(raw_df.columns)
    if missing_cols:
        raise ValueError(f"Dataset missing required columns: {sorted(missing_cols)}")

    original_count = len(raw_df)

    # Drop any rows with missing critical fields
    df = raw_df.dropna(subset=list(REQUIRED_COLUMNS)).copy()

    # Validate binary conversion values (strictly 0 or 1)
    conv_numeric = pd.to_numeric(df["conversion"], errors="coerce")
    if conv_numeric.isna().any() or not set(conv_numeric.unique()).issubset({0, 1}):
        raise ValueError("Column 'conversion' must contain only binary values (0 or 1).")

    # Assign stable deterministic customer_id from original row index
    df["customer_id"] = [f"hillstrom_{idx + 1:06d}" for idx in df.index]

    df["segment"] = df["segment"].astype(str).str.strip()
    excluded_mask = df["segment"] == "Womens E-Mail"
    excluded_count = int(excluded_mask.sum())

    # Filter to primary control vs treatment comparison
    df = df[df["segment"].isin(["No E-Mail", "Mens E-Mail"])].copy()
    df["raw_segment"] = df["segment"]
    df["variant"] = df["raw_segment"].map(
        {"No E-Mail": "control", "Mens E-Mail": "treatment"}
    )

    df["recency"] = pd.to_numeric(df["recency"], errors="coerce").fillna(0).astype(int)
    df["recency_group"] = df["recency"].map(derive_recency_group)
    df["history_segment"] = df["history_segment"].astype(str).str.strip()
    df["history"] = pd.to_numeric(df["history"], errors="coerce").fillna(0.0).astype(float)
    df["mens_history"] = pd.to_numeric(df["mens"], errors="coerce").fillna(0).astype(int).astype(bool)
    df["womens_history"] = pd.to_numeric(df["womens"], errors="coerce").fillna(0).astype(int).astype(bool)
    df["previous_purchase_behavior"] = [
        derive_previous_purchase_behavior(int(m), int(w))
        for m, w in zip(df["mens_history"], df["womens_history"], strict=True)
    ]
    df["zip_code"] = df["zip_code"].astype(str).str.strip()
    df["newbie"] = pd.to_numeric(df["newbie"], errors="coerce").fillna(0).astype(int).astype(bool)
    df["customer_type"] = df["newbie"].map({True: "New", False: "Returning"})
    df["channel"] = df["channel"].astype(str).str.strip()

    if "visit" in df.columns:
        df["visit"] = pd.to_numeric(df["visit"], errors="coerce").fillna(0).astype(int).astype(bool)
    else:
        df["visit"] = False

    df["converted"] = pd.to_numeric(df["conversion"], errors="coerce").astype(int).astype(bool)
    df["spend"] = pd.to_numeric(df["spend"], errors="coerce").fillna(0.0).astype(float)

    counts = {
        "original_record_count": original_count,
        "included_record_count": len(df),
        "excluded_record_count": excluded_count,
    }
    return df, counts


def seed_database(db: Session, csv_path: Path | None = None) -> Experiment:
    """Idempotently ingest the real Hillstrom dataset into PostgreSQL/SQLite."""
    existing = db.execute(
        select(Experiment).where(Experiment.name == EXPERIMENT_NAME)
    ).scalar_one_or_none()

    if existing is not None and existing.included_record_count > 0:
        return existing

    resolved_path = resolve_dataset_path(csv_path)
    df, counts = load_and_prepare_hillstrom(resolved_path)

    if existing is None:
        exp = Experiment(
            name=EXPERIMENT_NAME,
            hypothesis=(
                "Sending a targeted Men's Merchandise E-Mail campaign increases 2-week purchase "
                "conversion rate compared to sending No E-Mail (holdout control)."
            ),
            description=(
                "Primary randomized controlled comparison from the 2008 Kevin Hillstrom MineThatData "
                "E-Mail Analytics Challenge: Mens E-Mail (treatment) vs. No E-Mail (control). "
                "Womens E-Mail is excluded from the primary two-arm comparison."
            ),
            dataset_source=DATASET_SOURCE,
            control_label="No E-Mail",
            treatment_label="Mens E-Mail",
            excluded_groups="Womens E-Mail",
            original_record_count=counts["original_record_count"],
            included_record_count=counts["included_record_count"],
            excluded_record_count=counts["excluded_record_count"],
            expected_treatment_ratio=settings.expected_treatment_ratio,
        )
        db.add(exp)
        db.flush()
    else:
        exp = existing
        exp.original_record_count = counts["original_record_count"]
        exp.included_record_count = counts["included_record_count"]
        exp.excluded_record_count = counts["excluded_record_count"]
        db.flush()

    assignment_cols = [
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
    ]
    assignment_records = df[assignment_cols].to_dict(orient="records")
    for rec in assignment_records:
        rec["experiment_id"] = exp.id

    outcome_df = df[["customer_id", "visit", "converted", "spend"]].set_index("customer_id")

    chunk_size = int(os.getenv("INGEST_CHUNK_SIZE", "10000"))
    for start in range(0, len(assignment_records), chunk_size):
        chunk = assignment_records[start : start + chunk_size]
        inserted_rows = db.execute(
            insert(CustomerAssignment).returning(
                CustomerAssignment.id, CustomerAssignment.customer_id
            ),
            chunk,
        ).all()

        outcome_records = []
        for assignment_id, cust_id in inserted_rows:
            row = outcome_df.loc[cust_id]
            outcome_records.append(
                {
                    "experiment_id": exp.id,
                    "assignment_id": assignment_id,
                    "visit": bool(row["visit"]),
                    "converted": bool(row["converted"]),
                    "spend": float(row["spend"]),
                }
            )
        db.execute(insert(ConversionOutcome), outcome_records)

    db.commit()
    db.refresh(exp)
    return exp
