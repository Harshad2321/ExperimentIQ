import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.schemas import UpliftEvaluation, UpliftSegmentEstimate

PRE_TREATMENT_FEATURES = [
    "recency",
    "history",
    "history_segment",
    "mens_history",
    "womens_history",
    "zip_code",
    "newbie",
    "channel",
]

POST_TREATMENT_COLUMNS = {
    "conversion",
    "converted",
    "visit",
    "spend",
    "variant",
    "raw_segment",
    "predicted_uplift",
}

UPLIFT_LIMITATIONS = [
    (
        "Fundamental problem of causal inference: each customer is observed under only one "
        "assignment (control or treatment), so individual-level counterfactual uplift cannot be "
        "directly observed or verified with certainty."
    ),
    (
        "Low base conversion rates (~0.57% control, ~1.25% treatment) increase variance in "
        "T-learner probability differences, meaning predicted uplift is best used for segment-level "
        "ranking rather than individual-level causal claims."
    ),
    (
        "Two separate outcome models (T-learner) can experience differential regularization bias "
        "when treatment and control response surfaces differ in complexity."
    ),
]


def _build_preprocessor(X: pd.DataFrame) -> ColumnTransformer:
    cat_cols = [
        c
        for c in X.columns
        if not pd.api.types.is_numeric_dtype(X[c]) or pd.api.types.is_bool_dtype(X[c])
    ]
    num_cols = [c for c in X.columns if c not in cat_cols]

    transformers = []
    if cat_cols:
        transformers.append(
            (
                "cat",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        (
                            "ohe",
                            OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                        ),
                    ]
                ),
                cat_cols,
            )
        )
    if num_cols:
        transformers.append(
            (
                "num",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]
                ),
                num_cols,
            )
        )
    return ColumnTransformer(transformers=transformers)


def _safe_roc_auc(y_true: np.ndarray, y_prob: np.ndarray) -> float | None:
    if len(np.unique(y_true)) < 2:
        return None
    return round(float(roc_auc_score(y_true, y_prob)), 4)


def _safe_brier(y_true: np.ndarray, y_prob: np.ndarray) -> float | None:
    if len(y_true) == 0:
        return None
    return round(float(brier_score_loss(y_true, y_prob)), 6)


def _decile_observed_uplift(
    y: np.ndarray, is_treatment: np.ndarray, tau: np.ndarray, top: bool = True
) -> float | None:
    if len(tau) < 40:
        return None
    if top:
        threshold = np.quantile(tau, 0.90)
        mask = tau >= threshold
    else:
        threshold = np.quantile(tau, 0.10)
        mask = tau <= threshold
    ctrl_m = mask & (~is_treatment)
    trt_m = mask & is_treatment
    if not ctrl_m.any() or not trt_m.any():
        return None
    return round(float(y[trt_m].mean() - y[ctrl_m].mean()), 6)


def fit_and_evaluate_t_learner(
    df: pd.DataFrame,
    segment_dimensions: list[str],
    feature_cols: list[str] | None = None,
    random_state: int = 42,
) -> tuple[pd.DataFrame, UpliftEvaluation, list[UpliftSegmentEstimate]]:
    """
    Fit a Scikit-learn T-Learner on pre-treatment features, evaluate on a 30% held-out
    split, and aggregate uplift predictions across customer segments.
    """
    requested = feature_cols if feature_cols is not None else PRE_TREATMENT_FEATURES
    leakage = set(requested) & POST_TREATMENT_COLUMNS
    if leakage:
        raise ValueError(f"Post-treatment feature leakage detected: {sorted(leakage)}")

    valid_cols = [c for c in requested if c in df.columns]
    if not valid_cols or len(df) < 20:
        out_df = df.copy()
        out_df["predicted_control_prob"] = 0.0
        out_df["predicted_treatment_prob"] = 0.0
        out_df["predicted_uplift"] = 0.0
        eval_obj = UpliftEvaluation(
            model_type="T-Learner (Fallback Constant)",
            features_used=valid_cols,
            train_samples=len(df),
            test_samples=0,
            mean_predicted_uplift_test=0.0,
            observed_ate_test=0.0,
            limitations=UPLIFT_LIMITATIONS,
        )
        return out_df, eval_obj, []

    X = df[valid_cols].copy()
    for c in X.columns:
        if pd.api.types.is_bool_dtype(X[c]) or not pd.api.types.is_numeric_dtype(X[c]):
            X[c] = X[c].astype(str)

    y = df["converted"].astype(int).to_numpy()
    is_treatment = (df["variant"] == "treatment").to_numpy()

    strat_key = pd.Series(is_treatment.astype(int) * 2 + y, index=df.index)
    can_stratify = strat_key.value_counts().min() >= 2

    idx_all = np.arange(len(df))
    train_idx, test_idx = train_test_split(
        idx_all,
        test_size=0.30,
        random_state=random_state,
        stratify=strat_key if can_stratify else None,
    )

    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y[train_idx], y[test_idx]
    trt_train, trt_test = is_treatment[train_idx], is_treatment[test_idx]

    preprocessor = _build_preprocessor(X_train)
    X_train_enc = preprocessor.fit_transform(X_train)
    X_test_enc = preprocessor.transform(X_test)
    X_all_enc = preprocessor.transform(X)

    ctrl_train = ~trt_train
    if len(np.unique(y_train[ctrl_train])) < 2 or len(np.unique(y_train[trt_train])) < 2:
        p_c = float(y_train[ctrl_train].mean()) if ctrl_train.any() else 0.0
        p_t = float(y_train[trt_train].mean()) if trt_train.any() else 0.0
        out_df = df.copy()
        out_df["predicted_control_prob"] = p_c
        out_df["predicted_treatment_prob"] = p_t
        out_df["predicted_uplift"] = p_t - p_c
        obs_ate_test = (
            float(y_test[trt_test].mean() - y_test[~trt_test].mean())
            if trt_test.any() and (~trt_test).any()
            else 0.0
        )
        eval_obj = UpliftEvaluation(
            model_type="T-Learner (Fallback Constant)",
            features_used=valid_cols,
            train_samples=len(train_idx),
            test_samples=len(test_idx),
            mean_predicted_uplift_test=round(p_t - p_c, 6),
            observed_ate_test=round(obs_ate_test, 6),
            limitations=UPLIFT_LIMITATIONS,
        )
        return out_df, eval_obj, _aggregate_segment_uplift(out_df, segment_dimensions)

    model_c = HistGradientBoostingClassifier(
        max_iter=100,
        max_depth=4,
        learning_rate=0.06,
        min_samples_leaf=50,
        random_state=random_state,
    )
    model_t = HistGradientBoostingClassifier(
        max_iter=100,
        max_depth=4,
        learning_rate=0.06,
        min_samples_leaf=50,
        random_state=random_state,
    )

    model_c.fit(X_train_enc[ctrl_train], y_train[ctrl_train])
    model_t.fit(X_train_enc[trt_train], y_train[trt_train])

    # Held-out test evaluation
    p0_test = model_c.predict_proba(X_test_enc)[:, 1]
    p1_test = model_t.predict_proba(X_test_enc)[:, 1]
    tau_test = p1_test - p0_test

    ctrl_test = ~trt_test
    ctrl_auc = _safe_roc_auc(y_test[ctrl_test], p0_test[ctrl_test])
    trt_auc = _safe_roc_auc(y_test[trt_test], p1_test[trt_test])
    ctrl_brier = _safe_brier(y_test[ctrl_test], p0_test[ctrl_test])
    trt_brier = _safe_brier(y_test[trt_test], p1_test[trt_test])

    obs_ate_test = (
        float(y_test[trt_test].mean() - y_test[ctrl_test].mean())
        if trt_test.any() and ctrl_test.any()
        else 0.0
    )

    top_decile = _decile_observed_uplift(y_test, trt_test, tau_test, top=True)
    bottom_decile = _decile_observed_uplift(y_test, trt_test, tau_test, top=False)

    # Predictions for full dataset for segment aggregation
    p0_all = model_c.predict_proba(X_all_enc)[:, 1]
    p1_all = model_t.predict_proba(X_all_enc)[:, 1]
    tau_all = p1_all - p0_all

    out_df = df.copy()
    out_df["predicted_control_prob"] = p0_all
    out_df["predicted_treatment_prob"] = p1_all
    out_df["predicted_uplift"] = tau_all

    eval_obj = UpliftEvaluation(
        model_type="T-Learner (HistGradientBoostingClassifier)",
        features_used=valid_cols,
        train_samples=len(train_idx),
        test_samples=len(test_idx),
        control_roc_auc=ctrl_auc,
        treatment_roc_auc=trt_auc,
        control_brier_score=ctrl_brier,
        treatment_brier_score=trt_brier,
        mean_predicted_uplift_test=round(float(np.mean(tau_test)), 6),
        observed_ate_test=round(obs_ate_test, 6),
        top_decile_observed_uplift=top_decile,
        bottom_decile_observed_uplift=bottom_decile,
        limitations=UPLIFT_LIMITATIONS,
    )

    seg_uplift = _aggregate_segment_uplift(out_df, segment_dimensions)
    return out_df, eval_obj, seg_uplift


def _aggregate_segment_uplift(
    df: pd.DataFrame, dimensions: list[str]
) -> list[UpliftSegmentEstimate]:
    estimates: list[UpliftSegmentEstimate] = []
    for dim in dimensions:
        if dim not in df.columns:
            continue
        for seg_val, grp in df.groupby(dim, observed=True):
            n = len(grp)
            if n == 0:
                continue
            p0 = float(grp["predicted_control_prob"].mean())
            p1 = float(grp["predicted_treatment_prob"].mean())
            mean_tau = float(grp["predicted_uplift"].mean())
            inc_conv = mean_tau * n
            estimates.append(
                UpliftSegmentEstimate(
                    dimension=dim,
                    segment=str(seg_val),
                    customer_count=n,
                    predicted_control_rate=round(p0, 6),
                    predicted_treatment_rate=round(p1, 6),
                    mean_predicted_uplift=round(mean_tau, 6),
                    estimated_incremental_conversions=round(inc_conv, 2),
                )
            )
    estimates.sort(key=lambda x: (x.dimension, -x.mean_predicted_uplift))
    return estimates
