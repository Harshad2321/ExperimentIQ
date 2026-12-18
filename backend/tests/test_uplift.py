import numpy as np
import pandas as pd
import pytest

from app.uplift import PRE_TREATMENT_FEATURES, fit_and_evaluate_t_learner


def _make_synthetic_df(n: int = 400) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    variants = rng.choice(["control", "treatment"], size=n)
    channels = rng.choice(["Web", "Phone", "Multichannel"], size=n)
    recency = rng.integers(1, 13, size=n)
    history = rng.uniform(20, 800, size=n)
    newbie = rng.integers(0, 2, size=n).astype(bool)
    mens_h = rng.integers(0, 2, size=n).astype(bool)
    womens_h = rng.integers(0, 2, size=n).astype(bool)
    zip_code = rng.choice(["Urban", "Surburban", "Rural"], size=n)
    hist_seg = np.where(history < 200, "1) $0 - $100", "3) $200 - $350")

    prob = np.where(variants == "treatment", 0.15, 0.05) + np.where(channels == "Multichannel", 0.08, 0.0)
    converted = rng.random(size=n) < prob

    return pd.DataFrame(
        {
            "variant": variants,
            "converted": converted,
            "recency": recency,
            "history": history,
            "history_segment": hist_seg,
            "mens_history": mens_h,
            "womens_history": womens_h,
            "zip_code": zip_code,
            "newbie": newbie,
            "channel": channels,
        }
    )


def test_t_learner_rejects_post_treatment_leakage():
    df = _make_synthetic_df(100)
    df["spend"] = 0.0
    with pytest.raises(ValueError, match="leakage"):
        fit_and_evaluate_t_learner(df, ["channel"], feature_cols=["recency", "spend"])


def test_t_learner_fits_and_evaluates_on_held_out_data():
    df = _make_synthetic_df(400)
    out_df, evaluation, seg_uplift = fit_and_evaluate_t_learner(
        df, segment_dimensions=["channel"]
    )
    assert "predicted_uplift" in out_df.columns
    assert evaluation.train_samples == 280
    assert evaluation.test_samples == 120
    assert set(evaluation.features_used) == set(PRE_TREATMENT_FEATURES)
    assert len(evaluation.limitations) >= 2
    assert len(seg_uplift) == 3
    for item in seg_uplift:
        assert item.customer_count > 0
