import math
from datetime import UTC, datetime

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportions_ztest

from app.schemas import (
    PowerAnalysis,
    SegmentResult,
    SRMCheck,
    SummaryResponse,
    VariantMetrics,
)


def wilson_confidence_interval(
    conversions: int, n: int, alpha: float = 0.05
) -> tuple[float, float]:
    """Compute Wilson score confidence interval for a binomial proportion."""
    if n <= 0:
        return (0.0, 0.0)
    z = float(stats.norm.ppf(1.0 - alpha / 2.0))
    p = conversions / n
    denom = 1.0 + (z**2) / n
    center = (p + (z**2) / (2.0 * n)) / denom
    half_width = (z * math.sqrt((p * (1.0 - p) + (z**2) / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half_width), min(1.0, center + half_width))


def two_proportion_z_test(
    conv_c: int, n_c: int, conv_t: int, n_t: int, alpha: float = 0.05
) -> tuple[float, float, float, float]:
    """
    Two-sided two-proportion z-test (pooled SE) and unpooled Wald CI for lift (p_t - p_c).

    Returns:
        (z_statistic, p_value, ci_lower, ci_upper)
    """
    if n_c <= 0 or n_t <= 0:
        return (0.0, 1.0, 0.0, 0.0)

    p_c = conv_c / n_c
    p_t = conv_t / n_t
    diff = p_t - p_c

    p_pool = (conv_c + conv_t) / (n_c + n_t)
    if p_pool == 0.0 or p_pool == 1.0:
        z_stat = 0.0
        p_val = 1.0
    else:
        z_stat_arr, p_val_arr = proportions_ztest(
            count=np.array([conv_t, conv_c], dtype=float),
            nobs=np.array([n_t, n_c], dtype=float),
            alternative="two-sided",
        )
        z_stat = float(z_stat_arr)
        p_val = float(p_val_arr)

    se_unpooled = math.sqrt(
        max(0.0, (p_c * (1.0 - p_c)) / n_c + (p_t * (1.0 - p_t)) / n_t)
    )
    z_crit = float(stats.norm.ppf(1.0 - alpha / 2.0))
    ci_lower = diff - z_crit * se_unpooled
    ci_upper = diff + z_crit * se_unpooled
    return (float(z_stat), float(p_val), float(ci_lower), float(ci_upper))


def chi_square_test(conv_c: int, n_c: int, conv_t: int, n_t: int) -> tuple[float, float]:
    """Compute Pearson chi-square test of independence on a 2x2 conversion table."""
    if n_c <= 0 or n_t <= 0:
        return (0.0, 1.0)
    non_conv_c = n_c - conv_c
    non_conv_t = n_t - conv_t
    table = np.array([[conv_c, non_conv_c], [conv_t, non_conv_t]], dtype=float)
    if np.any(table.sum(axis=0) == 0) or np.any(table.sum(axis=1) == 0):
        return (0.0, 1.0)
    chi2, p_val, _, _ = stats.chi2_contingency(table, correction=False)
    return (float(chi2), float(p_val))


def check_srm(
    n_c: int, n_t: int, expected_treatment_ratio: float = 0.5
) -> SRMCheck:
    """Run chi-square goodness-of-fit test to detect Sample Ratio Mismatch (SRM)."""
    total = n_c + n_t
    if total <= 0:
        return SRMCheck(
            expected_treatment_ratio=expected_treatment_ratio,
            observed_treatment_ratio=0.0,
            chi2_statistic=0.0,
            p_value=1.0,
            srm_detected=False,
            note="No observations available.",
        )

    observed_ratio = n_t / total
    exp_t = total * expected_treatment_ratio
    exp_c = total * (1.0 - expected_treatment_ratio)
    chi2, p_val = stats.chisquare(f_obs=[n_c, n_t], f_exp=[exp_c, exp_t])
    srm_detected = bool(p_val < 0.001)

    if srm_detected:
        note = (
            f"SRM detected vs {expected_treatment_ratio:.1%}/{1 - expected_treatment_ratio:.1%} "
            f"expected split (observed treatment share: {observed_ratio:.2%}, p={p_val:.2e}). "
            "Investigate randomization or logging pipeline before trusting lift."
        )
    else:
        note = (
            f"No SRM detected against {expected_treatment_ratio:.1%}/{1 - expected_treatment_ratio:.1%} "
            f"split (observed treatment share: {observed_ratio:.2%}, p={p_val:.4f})."
        )

    return SRMCheck(
        expected_treatment_ratio=round(expected_treatment_ratio, 4),
        observed_treatment_ratio=round(observed_ratio, 6),
        chi2_statistic=float(chi2),
        p_value=float(p_val),
        srm_detected=srm_detected,
        note=note,
    )


def compute_power_and_mde(
    conv_c: int,
    n_c: int,
    conv_t: int,
    n_t: int,
    alpha: float = 0.05,
    target_power: float = 0.80,
) -> PowerAnalysis:
    """Compute achieved statistical power and minimum detectable effect (MDE)."""
    if n_c <= 0 or n_t <= 0:
        return PowerAnalysis(
            alpha=alpha,
            target_power=target_power,
            achieved_power=0.0,
            mde_absolute=0.0,
            mde_relative=0.0,
        )

    p_c = conv_c / n_c
    p_t = conv_t / n_t
    diff = abs(p_t - p_c)

    z_alpha = float(stats.norm.ppf(1.0 - alpha / 2.0))
    z_beta = float(stats.norm.ppf(target_power))

    se_mde = math.sqrt(max(1e-12, p_c * (1.0 - p_c) * (1.0 / n_c + 1.0 / n_t)))
    mde_abs = (z_alpha + z_beta) * se_mde
    mde_rel = (mde_abs / p_c) if p_c > 0 else 0.0

    p_pool = (conv_c + conv_t) / (n_c + n_t)
    se_null = math.sqrt(max(1e-12, p_pool * (1.0 - p_pool) * (1.0 / n_c + 1.0 / n_t)))
    se_alt = math.sqrt(
        max(1e-12, (p_c * (1.0 - p_c)) / n_c + (p_t * (1.0 - p_t)) / n_t)
    )

    if diff == 0.0:
        achieved_power = alpha
    else:
        upper = float(stats.norm.cdf((diff - z_alpha * se_null) / se_alt))
        lower = float(stats.norm.cdf((-diff - z_alpha * se_null) / se_alt))
        achieved_power = min(1.0, max(0.0, upper + lower))

    return PowerAnalysis(
        alpha=alpha,
        target_power=target_power,
        achieved_power=round(achieved_power, 6),
        mde_absolute=round(mde_abs, 6),
        mde_relative=round(mde_rel, 6),
    )


def _variant_metrics(
    df: pd.DataFrame, variant: str, raw_label: str, alpha: float
) -> VariantMetrics:
    sub = df[df["variant"] == variant]
    n = len(sub)
    conv = int(sub["converted"].sum()) if n > 0 else 0
    rate = (conv / n) if n > 0 else 0.0
    ci_l, ci_u = wilson_confidence_interval(conv, n, alpha=alpha)
    total_spend = float(sub["spend"].sum()) if "spend" in sub.columns and n > 0 else 0.0
    avg_spend = (total_spend / n) if n > 0 else 0.0
    return VariantMetrics(
        variant=variant,
        raw_label=raw_label,
        users=n,
        conversions=conv,
        conversion_rate=round(rate, 6),
        ci_lower=round(ci_l, 6),
        ci_upper=round(ci_u, 6),
        total_spend=round(total_spend, 2),
        avg_spend_per_user=round(avg_spend, 4),
    )


def compute_summary(
    df: pd.DataFrame,
    experiment_id: int,
    experiment_name: str,
    dataset_source: str,
    control_label: str,
    treatment_label: str,
    expected_treatment_ratio: float = 0.5,
    alpha: float = 0.05,
    target_power: float = 0.80,
    practical_lift_threshold: float = 0.001,
) -> SummaryResponse:
    """Compute full experiment summary statistics."""
    ctrl = _variant_metrics(df, "control", control_label, alpha)
    trt = _variant_metrics(df, "treatment", treatment_label, alpha)

    abs_lift = trt.conversion_rate - ctrl.conversion_rate
    rel_lift = (abs_lift / ctrl.conversion_rate) if ctrl.conversion_rate > 0 else 0.0

    z_stat, z_p, lift_ci_l, lift_ci_u = two_proportion_z_test(
        ctrl.conversions, ctrl.users, trt.conversions, trt.users, alpha=alpha
    )
    chi2_stat, chi2_p = chi_square_test(
        ctrl.conversions, ctrl.users, trt.conversions, trt.users
    )
    srm = check_srm(ctrl.users, trt.users, expected_treatment_ratio=expected_treatment_ratio)
    power = compute_power_and_mde(
        ctrl.conversions,
        ctrl.users,
        trt.conversions,
        trt.users,
        alpha=alpha,
        target_power=target_power,
    )

    stat_sig = bool(z_p < alpha)
    pract_sig = bool(abs(abs_lift) >= practical_lift_threshold)

    return SummaryResponse(
        experiment_id=experiment_id,
        experiment_name=experiment_name,
        dataset_source=dataset_source,
        total_users=ctrl.users + trt.users,
        control=ctrl,
        treatment=trt,
        absolute_lift=round(abs_lift, 6),
        relative_lift=round(rel_lift, 6),
        lift_ci_lower=round(lift_ci_l, 6),
        lift_ci_upper=round(lift_ci_u, 6),
        z_statistic=round(z_stat, 4),
        z_p_value=float(z_p),
        chi2_statistic=round(chi2_stat, 4),
        chi2_p_value=float(chi2_p),
        statistically_significant=stat_sig,
        practically_significant=pract_sig,
        practical_lift_threshold=practical_lift_threshold,
        srm=srm,
        power=power,
        computed_at=datetime.now(UTC),
    )


def compute_segment_breakdown(
    df: pd.DataFrame,
    dimensions: list[str],
    alpha: float = 0.05,
    min_segment_sample_size: int = 200,
) -> list[SegmentResult]:
    """
    Compute segment-level conversion rates, lifts, CIs, Holm-adjusted p-values,
    and reliability flags across specified pre-treatment dimensions.
    """
    raw_results: list[dict] = []
    min_arm_size = max(30, min_segment_sample_size // 2)

    for dim in dimensions:
        if dim not in df.columns:
            continue
        for seg_val, grp in df.groupby(dim, observed=True):
            ctrl = grp[grp["variant"] == "control"]
            trt = grp[grp["variant"] == "treatment"]
            n_c, n_t = len(ctrl), len(trt)
            if n_c == 0 or n_t == 0:
                continue

            conv_c = int(ctrl["converted"].sum())
            conv_t = int(trt["converted"].sum())
            p_c = conv_c / n_c
            p_t = conv_t / n_t
            abs_lift = p_t - p_c
            rel_lift = (abs_lift / p_c) if p_c > 0 else 0.0

            z_stat, p_val, ci_l, ci_u = two_proportion_z_test(
                conv_c, n_c, conv_t, n_t, alpha=alpha
            )

            total_seg = n_c + n_t
            is_reliable = (
                total_seg >= min_segment_sample_size
                and n_c >= min_arm_size
                and n_t >= min_arm_size
            )
            reliability_note = None
            if not is_reliable:
                reliability_note = (
                    f"Low sample size (control={n_c}, treatment={n_t}); "
                    "interpret with caution."
                )

            raw_results.append(
                {
                    "dimension": dim,
                    "segment": str(seg_val),
                    "control_users": n_c,
                    "control_conversions": conv_c,
                    "control_rate": round(p_c, 6),
                    "treatment_users": n_t,
                    "treatment_conversions": conv_t,
                    "treatment_rate": round(p_t, 6),
                    "absolute_lift": round(abs_lift, 6),
                    "relative_lift": round(rel_lift, 6),
                    "lift_ci_lower": round(ci_l, 6),
                    "lift_ci_upper": round(ci_u, 6),
                    "z_statistic": round(z_stat, 4),
                    "z_p_value": float(p_val),
                    "is_reliable": is_reliable,
                    "reliability_note": reliability_note,
                }
            )

    if not raw_results:
        return []

    p_vals = [r["z_p_value"] for r in raw_results]
    _, adj_p_vals, _, _ = multipletests(p_vals, alpha=alpha, method="holm")

    results: list[SegmentResult] = []
    for r, adj_p in zip(raw_results, adj_p_vals, strict=True):
        results.append(
            SegmentResult(
                **r,
                adjusted_p_value=float(adj_p),
                statistically_significant=bool(r["z_p_value"] < alpha and r["is_reliable"]),
            )
        )

    results.sort(key=lambda x: (x.dimension, x.segment))
    return results
