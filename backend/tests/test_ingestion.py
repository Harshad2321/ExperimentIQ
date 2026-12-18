from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.ingest import load_and_prepare_hillstrom, seed_database
from app.models import ConversionOutcome, CustomerAssignment


def _write_sample_hillstrom_csv(path: Path) -> None:
    df = pd.DataFrame(
        [
            {
                "recency": 3,
                "history_segment": "2) $100 - $200",
                "history": 150.0,
                "mens": 1,
                "womens": 0,
                "zip_code": "Urban",
                "newbie": 0,
                "channel": "Web",
                "segment": "Mens E-Mail",
                "visit": 1,
                "conversion": 1,
                "spend": 49.99,
            },
            {
                "recency": 8,
                "history_segment": "1) $0 - $100",
                "history": 45.0,
                "mens": 0,
                "womens": 1,
                "zip_code": "Surburban",
                "newbie": 1,
                "channel": "Phone",
                "segment": "No E-Mail",
                "visit": 0,
                "conversion": 0,
                "spend": 0.0,
            },
            {
                "recency": 5,
                "history_segment": "3) $200 - $350",
                "history": 250.0,
                "mens": 0,
                "womens": 1,
                "zip_code": "Rural",
                "newbie": 0,
                "channel": "Multichannel",
                "segment": "Womens E-Mail",
                "visit": 1,
                "conversion": 0,
                "spend": 0.0,
            },
        ]
    )
    df.to_csv(path, index=False)


def test_load_and_prepare_hillstrom_excludes_womens_and_maps_fields(tmp_path: Path):
    csv_path = tmp_path / "hillstrom_sample.csv"
    _write_sample_hillstrom_csv(csv_path)

    df, counts = load_and_prepare_hillstrom(csv_path)
    assert counts["original_record_count"] == 3
    assert counts["excluded_record_count"] == 1
    assert counts["included_record_count"] == 2
    assert set(df["variant"]) == {"control", "treatment"}
    assert set(df["customer_type"]) == {"New", "Returning"}
    assert set(df["recency_group"]) == {"1-3 months", "7-9 months"}
    assert set(df["previous_purchase_behavior"]) == {"Mens Only", "Womens Only"}


def test_load_and_prepare_hillstrom_rejects_invalid_schema(tmp_path: Path):
    bad_csv = tmp_path / "bad.csv"
    pd.DataFrame([{"recency": 1, "segment": "No E-Mail"}]).to_csv(bad_csv, index=False)
    with pytest.raises(ValueError, match="missing required columns"):
        load_and_prepare_hillstrom(bad_csv)


def test_seed_database_is_idempotent(tmp_path: Path):
    csv_path = tmp_path / "hillstrom_sample.csv"
    _write_sample_hillstrom_csv(csv_path)

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)

    with Session() as db:
        exp1 = seed_database(db, csv_path=csv_path)
        exp2 = seed_database(db, csv_path=csv_path)
        assert exp1.id == exp2.id

        assign_count = db.execute(select(func.count(CustomerAssignment.id))).scalar_one()
        outcome_count = db.execute(select(func.count(ConversionOutcome.id))).scalar_one()
        assert assign_count == 2
        assert outcome_count == 2
