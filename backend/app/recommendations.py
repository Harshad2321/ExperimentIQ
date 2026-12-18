from app.schemas import RecommendationResponse, SegmentResult, SummaryResponse


def build_recommendation(
    summary: SummaryResponse,
    segments: list[SegmentResult] | None = None,
) -> RecommendationResponse:
    """
    Generate a structured business recommendation from computed statistical results.

    Possible decisions:
      - INVESTIGATE EXPERIMENT: SRM detected or severe data quality anomaly.
      - DO NOT SHIP: Statistically significant negative treatment effect.
      - SHIP / SCALE: Statistically significant positive lift, valid SRM, and
        commercially meaningful improvement above the practical lift threshold.
      - TARGETED ROLLOUT: Overall effect is not compelling, but sufficiently supported
        segments show statistically significant positive lift after Holm-Bonferroni
        multiple-comparison adjustment.
      - INCONCLUSIVE: Insufficient evidence to make a confident shipping decision.
    """
    seg_list = segments or []
    reliable_segs = [s for s in seg_list if s.is_reliable]

    # Top performing reliable segments (positive lift, sorted by absolute lift)
    positive_reliable = sorted(
        [s for s in reliable_segs if s.absolute_lift > 0],
        key=lambda s: s.absolute_lift,
        reverse=True,
    )
    best_segments_text = [
        (
            f"{s.dimension} = {s.segment}: {s.absolute_lift:+.2%} abs lift "
            f"({s.relative_lift:+.1%} rel, adj p={s.adjusted_p_value:.4f}, "
            f"n={s.control_users + s.treatment_users:,})"
        )
        for s in positive_reliable[:4]
    ]

    # Segments that remain significant after multiple-comparison adjustment
    adj_sig_positive = [
        s
        for s in reliable_segs
        if s.adjusted_p_value < summary.power.alpha and s.absolute_lift > 0
    ]

    stat_evidence = [
        (
            f"Control ({summary.control.raw_label}): "
            f"{summary.control.conversions:,} / {summary.control.users:,} "
            f"({summary.control.conversion_rate:.2%})"
        ),
        (
            f"Treatment ({summary.treatment.raw_label}): "
            f"{summary.treatment.conversions:,} / {summary.treatment.users:,} "
            f"({summary.treatment.conversion_rate:.2%})"
        ),
        (
            f"Absolute lift: {summary.absolute_lift:+.2%} "
            f"(95% CI: [{summary.lift_ci_lower:+.2%}, {summary.lift_ci_upper:+.2%}]), "
            f"Relative lift: {summary.relative_lift:+.1%}"
        ),
        (
            f"Two-proportion z-test: z={summary.z_statistic:.2f}, p={summary.z_p_value:.2e}; "
            f"Chi-square={summary.chi2_statistic:.2f}, p={summary.chi2_p_value:.2e}"
        ),
        (
            f"Achieved power: {summary.power.achieved_power:.1%}; "
            f"MDE (80% power): {summary.power.mde_absolute:.2%} abs ({summary.power.mde_relative:.1%} rel)"
        ),
        summary.srm.note,
    ]

    risks = [
        "Observed conversion rates are from a 2-week post-campaign window; long-term retention and unsubscribe rates are not measured.",
    ]
    unreliable_count = len(seg_list) - len(reliable_segs)
    if unreliable_count > 0:
        risks.append(
            f"{unreliable_count} segment(s) were flagged for low sample size and excluded from primary decisioning."
        )
    if summary.power.achieved_power < summary.power.target_power:
        risks.append(
            f"Achieved power ({summary.power.achieved_power:.1%}) is below the {summary.power.target_power:.0%} target, increasing false-negative risk."
        )

    # 1. INVESTIGATE EXPERIMENT (SRM or invalid sample)
    if summary.srm.srm_detected or summary.total_users == 0:
        reasoning = [
            summary.srm.note,
            (
                "Sample Ratio Mismatch invalidates randomization assumptions; observed lift "
                f"({summary.absolute_lift:+.2%}) may reflect selection or logging bias rather than causal impact."
            ),
        ]
        return RecommendationResponse(
            experiment_name=summary.experiment_name,
            decision="INVESTIGATE EXPERIMENT",
            headline="Do not act on results yet — Sample Ratio Mismatch (SRM) detected.",
            reasoning=reasoning,
            statistical_evidence=stat_evidence,
            best_performing_segments=best_segments_text,
            risks_and_limitations=risks,
            suggested_next_action=(
                "Audit assignment hashing, bot filtering, and event ingestion pipelines to resolve "
                "the allocation imbalance before re-running the experiment."
            ),
        )

    # 2. DO NOT SHIP (Statistically significant negative effect)
    if summary.statistically_significant and summary.absolute_lift < 0:
        reasoning = [
            (
                f"Treatment underperformed control by {summary.absolute_lift:+.2%} absolute "
                f"({summary.relative_lift:+.1%} relative, p={summary.z_p_value:.2e})."
            ),
            "The 95% confidence interval lies strictly below zero, indicating a reliable negative effect.",
        ]
        return RecommendationResponse(
            experiment_name=summary.experiment_name,
            decision="DO NOT SHIP",
            headline="Do not ship — treatment caused a statistically significant drop in conversion.",
            reasoning=reasoning,
            statistical_evidence=stat_evidence,
            best_performing_segments=best_segments_text,
            risks_and_limitations=risks,
            suggested_next_action=(
                "Keep the control experience, archive this variant, and review messaging or targeting "
                "hypotheses before designing a follow-up test."
            ),
        )

    # 3. SHIP / SCALE (Statistically significant positive + practical significance + valid SRM)
    if (
        summary.statistically_significant
        and summary.absolute_lift > 0
        and summary.practically_significant
    ):
        reasoning = [
            (
                f"Treatment outperformed control by {summary.absolute_lift:+.2%} absolute "
                f"({summary.relative_lift:+.1%} relative, p={summary.z_p_value:.2e})."
            ),
            (
                f"Lift exceeds the practical significance threshold of "
                f"{summary.practical_lift_threshold:.2%}, and average spend per user changed from "
                f"${summary.control.avg_spend_per_user:.2f} to ${summary.treatment.avg_spend_per_user:.2f}."
            ),
            "No Sample Ratio Mismatch was detected, supporting unbiased randomization.",
        ]
        return RecommendationResponse(
            experiment_name=summary.experiment_name,
            decision="SHIP / SCALE",
            headline="Ship and scale — statistically and practically significant positive lift with valid randomization.",
            reasoning=reasoning,
            statistical_evidence=stat_evidence,
            best_performing_segments=best_segments_text,
            risks_and_limitations=risks,
            suggested_next_action=(
                "Roll out the treatment campaign to the eligible audience while monitoring "
                "post-launch conversion, revenue per user, and email opt-out rates."
            ),
        )

    # 4. TARGETED ROLLOUT (Overall effect not compelling, but Holm-adjusted segments show positive lift)
    if adj_sig_positive:
        reasoning = [
            (
                f"Overall experiment lift ({summary.absolute_lift:+.2%}, p={summary.z_p_value:.4f}) "
                "did not meet full-rollout criteria."
            ),
            (
                f"However, {len(adj_sig_positive)} well-powered segment(s) demonstrated statistically "
                "significant positive lift even after Holm-Bonferroni multiple-comparison correction."
            ),
        ]
        return RecommendationResponse(
            experiment_name=summary.experiment_name,
            decision="TARGETED ROLLOUT",
            headline="Targeted rollout — deploy only to high-uplift, statistically supported segments.",
            reasoning=reasoning,
            statistical_evidence=stat_evidence,
            best_performing_segments=best_segments_text,
            risks_and_limitations=risks,
            suggested_next_action=(
                "Launch treatment selectively to the top Holm-significant segments and run a "
                "confirmatory holdout test to validate sustained incremental lift."
            ),
        )

    # 5. INCONCLUSIVE (Insufficient evidence)
    reasoning = [
        (
            f"Observed lift ({summary.absolute_lift:+.2%}, p={summary.z_p_value:.4f}) is not "
            "statistically and practically compelling at the current sample size."
        ),
        (
            f"Minimum Detectable Effect at {summary.power.target_power:.0%} power is "
            f"{summary.power.mde_absolute:.2%} absolute ({summary.power.mde_relative:.1%} relative)."
        ),
    ]
    return RecommendationResponse(
        experiment_name=summary.experiment_name,
        decision="INCONCLUSIVE",
        headline="Inconclusive — insufficient evidence to ship or reject the treatment.",
        reasoning=reasoning,
        statistical_evidence=stat_evidence,
        best_performing_segments=best_segments_text,
        risks_and_limitations=risks,
        suggested_next_action=(
            "Extend experiment duration or increase sample size if the business cares about "
            "effects smaller than the current MDE, or pivot to a stronger treatment hypothesis."
        ),
    )
