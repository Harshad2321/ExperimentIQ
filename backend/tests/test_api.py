from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.ingest import seed_database
from app.main import app


def _create_test_hillstrom_csv(path: Path, n: int = 120) -> None:
    rng = np.random.default_rng(7)
    segments = rng.choice(["No E-Mail", "Mens E-Mail", "Womens E-Mail"], size=n, p=[0.4, 0.4, 0.2])
    conv = np.where(segments == "Mens E-Mail", rng.random(n) < 0.15, rng.random(n) < 0.05).astype(int)
    df = pd.DataFrame(
        {
            "recency": rng.integers(1, 13, size=n),
            "history_segment": rng.choice(["1) $0 - $100", "2) $100 - $200"], size=n),
            "history": rng.uniform(10, 300, size=n).round(2),
            "mens": rng.integers(0, 2, size=n),
            "womens": rng.integers(0, 2, size=n),
            "zip_code": rng.choice(["Urban", "Surburban", "Rural"], size=n),
            "newbie": rng.integers(0, 2, size=n),
            "channel": rng.choice(["Web", "Phone", "Multichannel"], size=n),
            "segment": segments,
            "visit": conv,
            "conversion": conv,
            "spend": np.where(conv == 1, 50.0, 0.0),
        }
    )
    df.to_csv(path, index=False)


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test.db"
    csv_file = tmp_path / "hillstrom.csv"
    _create_test_hillstrom_csv(csv_file, n=180)

    engine = create_engine(
        f"sqlite:///{db_file}", connect_args={"check_same_thread": False}
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    with TestingSessionLocal() as db:
        seed_database(db, csv_path=csv_file)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def test_health_and_experiments_endpoints(client: TestClient):
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"
    assert h.json()["original_records"] == 180

    exps = client.get("/experiments")
    assert exps.status_code == 200
    data = exps.json()
    assert len(data) == 1
    exp_id = data[0]["id"]

    exp_detail = client.get(f"/experiments/{exp_id}")
    assert exp_detail.status_code == 200
    assert exp_detail.json()["excluded_groups"] == "Womens E-Mail"


def test_results_endpoints_and_refresh(client: TestClient):
    summary = client.get("/results/summary")
    assert summary.status_code == 200
    s_json = summary.json()
    assert "z_statistic" in s_json
    assert "srm" in s_json
    assert "power" in s_json

    segments = client.get("/results/segments")
    assert segments.status_code == 200
    assert "channel" in segments.json()["dimensions"]

    uplift = client.get("/results/uplift")
    assert uplift.status_code == 200
    assert "evaluation" in uplift.json()
    assert len(uplift.json()["evaluation"]["limitations"]) >= 1

    rec = client.get("/results/recommendation")
    assert rec.status_code == 200
    assert rec.json()["decision"] in {
        "SHIP / SCALE",
        "DO NOT SHIP",
        "TARGETED ROLLOUT",
        "INCONCLUSIVE",
        "INVESTIGATE EXPERIMENT",
    }

    refresh = client.post("/results/refresh")
    assert refresh.status_code == 200


def test_simulate_endpoint_valid_and_invalid(client: TestClient):
    csv_content = (
        "variant,converted,channel,customer_type\n"
        + "\n".join(["control,0,Web,Returning"] * 40)
        + "\n"
        + "\n".join(["control,1,Web,Returning"] * 5)
        + "\n"
        + "\n".join(["treatment,0,Web,Returning"] * 35)
        + "\n"
        + "\n".join(["treatment,1,Web,Returning"] * 10)
    )
    resp = client.post(
        "/simulate",
        files={"file": ("custom.csv", csv_content.encode("utf-8"), "text/csv")},
        data={"expected_treatment_ratio": "0.5"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["rows_processed"] == 90
    assert body["summary"]["total_users"] == 90
    assert body["recommendation"]["decision"]

    bad_resp = client.post(
        "/simulate",
        files={"file": ("bad.csv", b"foo,bar\n1,2\n", "text/csv")},
    )
    assert bad_resp.status_code == 400
