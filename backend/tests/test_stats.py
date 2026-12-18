import numpy as np
import pandas as pd
import pytest
from scipy import stats as scipy_stats
from statsmodels.stats.proportion import proportions_ztest

from app.recommendations import build_recommendation
from app.schemas import PowerAnalysis, SegmentResult, SRMCheck, SummaryResponse, VariantMetrics
from app.stats import (
    check_srm,
    chi_square_test,
    compute_power_and_mde,
    compute_segment_breakdown,
    two_proportion_z_test,
    wilson_confidence_interval,
)


def test_two_proportion_z_test_matches_statsmodels():
    conv_c, n_c = 122, 21306
    conv_t, n_t = 267, 21307

    z_stat, p_val, ci_l, ci_u = two_proportion_z_test(conv_c, n_c, conv_t, n_t, alpha=0.05)

    ref_z, ref_p = proportions_ztest(
        count=np.array([conv_t, conv_c], dtype=float),
        nobs=np.array([n_t, n_c], dtype=float),
        alternative="two-sided",
    )
    assert z_stat == pytest.approx(float(ref_z), rel=1e-9, abs=1e-9)
    assert p_val == pytest.approx(float(ref_p), rel=1e-9, abs=1e-9)
    assert ci_l < (conv_t / n_t - conv_c / n_c) < ci_u
    assert ci_l > 0.0


def test_chi_square_matches_scipy():
    conv_c, n_c = 122, 21306
    conv_t, n_t = 267, 21307

    chi2_stat, p_val = chi_square_test(conv_c, n_c, conv_t, n_t)
    table = np.array([[conv_c, n_c - conv_c], [conv_t, n_t - conv_t]], dtype=float)
    ref_chi2, ref_p, _, _ = scipy_stats.chi2_contingency(table, correction=False)

    assert chi2_stat == pytest.approx(float(ref_chi2), rel=1e-9)
    assert p_val == pytest.approx(float(ref_p), rel=1e-9)


def test_wilson_confidence_interval_bounds():
    ci_l, ci_u = wilson_confidence_interval(50, 1000, alpha=0.05)
    assert 0.0 < ci_l < 0.05 < ci_u < 1.0
    assert wilson_confidence_interval(0, 0) == (0.0, 0.0)


def test_srm_detection():
    ok = check_srm(21306, 21307, expected_treatment_ratio=0.5)
    assert not ok.srm_detected
    assert ok.p_value > 0.9

    bad = check_srm(25000, 17000, expected_treatment_ratio=0.5)
    assert bad.srm_detected
    assert bad.p_value < 0.001


def test_power_and_mde():
    power = compute_power_and_mde(122, 21306, 267, 21307, alpha=0.05, target_power=0.80)
    assert power.achieved_power > 0.99
    assert 0.0 < power.mde_absolute < 0.01
    assert power.mde_relative > 0.0


def test_segment_breakdown_flags_small_segments():
    rows = []
    # Large reliable segment: Web
    for i in range(300):
        rows.append({"variant": "control", "converted": i < 3, "channel": "Web"})
        rows.append({"variant": "treatment", "converted": i < 12, "channel": "Web"})
    # Small unreliable segment: Phone (only 20 per arm)
    for i in range(20):
        rows.append({"variant": "control", "converted": i == 0, "channel": "Phone"})
        rows.append({"variant": "treatment", "converted": i < 5, "channel": "Phone"})

    df = pd.DataFrame(rows)
    segs = compute_segment_breakdown(df, ["channel"], alpha=0.05, min_segment_sample_size=200)
    by_name = {s.segment: s for s in segs}

    assert by_name["Web"].is_reliable is True
    assert by_name["Web"].reliability_note is None
    assert by_name["Phone"].is_reliable is False
    assert by_name["Phone"].reliability_note is not None
    assert by_name["Phone"].statistically_significant is False


def _make_summary(
    abs_lift: float,
    p_val: float,
    srm_detected: bool = False,
    achieved_power: float = 0.90,
) -> SummaryResponse:
    p_c = 0.01
    p_t = p_c + abs_lift
    return SummaryResponse(
        experiment_id=1,
        experiment_name="test_exp",
        dataset_source="test",
        total_users=20000,
        control=VariantMetrics(
            variant="control",
            raw_label="No E-Mail",
            users=10000,
            conversions=int(10000 * p_c),
            conversion_rate=p_c,
            ci_lower=0.008,
            ci_upper=0.012,
        ),
        treatment=VariantMetrics(
            variant="treatment",
            raw_label="Mens E-Mail",
            users=10000,
            conversions=int(10000 * p_t),
            conversion_rate=p_t,
            ci_lower=p_t - 0.002,
            ci_upper=p_t + 0.002,
        ),
        absolute_lift=abs_lift,
        relative_lift=abs_lift / p_c,
        lift_ci_lower=abs_lift - 0.002,
        lift_ci_upper=abs_lift + 0.002,
        z_statistic=4.0 if abs_lift > 0 else -4.0,
        z_p_value=p_val,
        chi2_statistic=16.0,
        chi2_p_value=p_val,
        statistically_significant=p_val < 0.05,
        practically_significant=abs(abs_lift) >= 0.001,
        practical_lift_threshold=0.001,
        srm=SRMCheck(
            expected_treatment_ratio=0.5,
            observed_treatment_ratio=0.6 if srm_detected else 0.5,
            chi2_statistic=100.0 if srm_detected else 0.0,
            p_value=1e-10 if srm_detected else 1.0,
            srm_detected=srm_detected,
            note="SRM test",
        ),
        power=PowerAnalysis(
            alpha=0.05,
            target_power=0.80,
            achieved_power=achieved_power,
            mde_absolute=0.003,
            mde_relative=0.30,
        ),
    )


def test_recommendation_engine_all_outcomes():
    assert build_recommendation(_make_summary(0.005, 1e-6, srm_detected=True)).decision == "INVESTIGATE EXPERIMENT"
    assert build_recommendation(_make_summary(-0.005, 1e-6)).decision == "DO NOT SHIP"
    assert build_recommendation(_make_summary(0.005, 1e-6)).decision == "SHIP / SCALE"
    assert build_recommendation(_make_summary(0.0002, 0.70, achieved_power=0.15)).decision == "INCONCLUSIVE"

    seg = SegmentResult(
        dimension="channel",
        segment="Multichannel",
        control_users=1500,
        control_conversions=10,
        control_rate=10 / 1500,
        treatment_users=1500,
        treatment_conversions=40,
        treatment_rate=40 / 1500,
        absolute_lift=30 / 1500,
        relative_lift=3.0,
        lift_ci_lower=0.01,
        lift_ci_upper=0.03,
        z_statistic=4.2,
        z_p_value=0.0001,
        adjusted_p_value=0.001,
        statistically_significant=True,
        is_reliable=True,
    )
    assert build_recommendation(_make_summary(0.0002, 0.70), segments=[seg]).decision == "TARGETED ROLLOUT"
