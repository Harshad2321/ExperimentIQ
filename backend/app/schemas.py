from datetime import datetime

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health check response reporting DB connectivity and active experiment status."""

    status: str
    database: str
    experiment: str | None = None
    included_users: int = 0
    original_records: int = 0


class ExperimentSummary(BaseModel):
    """Metadata and provenance for a registered experiment."""

    id: int
    name: str
    hypothesis: str
    description: str
    dataset_source: str
    control_label: str
    treatment_label: str
    excluded_groups: str
    original_record_count: int
    included_record_count: int
    excluded_record_count: int
    expected_treatment_ratio: float
    created_at: datetime
    unavailable_features: list[str] = Field(
        default_factory=lambda: ["device_type (not present in Hillstrom 2008 source dataset)"]
    )
    data_quality_checks: list[str] = Field(default_factory=list)
    last_analyzed_at: datetime | None = None


class VariantMetrics(BaseModel):
    """Conversion metrics and Wilson score CI for a single variant."""

    variant: str
    raw_label: str
    users: int
    conversions: int
    conversion_rate: float
    ci_lower: float
    ci_upper: float
    total_spend: float = 0.0
    avg_spend_per_user: float = 0.0


class SRMCheck(BaseModel):
    """Sample Ratio Mismatch (SRM) chi-square goodness-of-fit test result."""

    expected_treatment_ratio: float
    observed_treatment_ratio: float
    chi2_statistic: float
    p_value: float
    srm_detected: bool
    note: str


class PowerAnalysis(BaseModel):
    """Statistical power and minimum detectable effect (MDE) summary."""

    alpha: float
    target_power: float
    achieved_power: float
    mde_absolute: float
    mde_relative: float


class SummaryResponse(BaseModel):
    """Response model for GET /results/summary."""

    experiment_id: int
    experiment_name: str
    dataset_source: str
    total_users: int
    control: VariantMetrics
    treatment: VariantMetrics
    absolute_lift: float
    relative_lift: float
    lift_ci_lower: float
    lift_ci_upper: float
    z_statistic: float
    z_p_value: float
    chi2_statistic: float
    chi2_p_value: float
    statistically_significant: bool
    practically_significant: bool
    practical_lift_threshold: float
    srm: SRMCheck
    power: PowerAnalysis
    computed_at: datetime | None = None


class SegmentResult(BaseModel):
    """Statistical breakdown for a single customer segment."""

    dimension: str
    segment: str
    control_users: int
    control_conversions: int
    control_rate: float
    treatment_users: int
    treatment_conversions: int
    treatment_rate: float
    absolute_lift: float
    relative_lift: float
    lift_ci_lower: float
    lift_ci_upper: float
    z_statistic: float
    z_p_value: float
    adjusted_p_value: float
    statistically_significant: bool
    is_reliable: bool
    reliability_note: str | None = None


class SegmentsResponse(BaseModel):
    """Response model for GET /results/segments."""

    experiment_name: str
    dimensions: list[str]
    min_segment_sample_size: int
    segments: list[SegmentResult]


class UpliftSegmentEstimate(BaseModel):
    """T-learner heterogeneous treatment effect estimate aggregated by segment."""

    dimension: str
    segment: str
    customer_count: int
    predicted_control_rate: float
    predicted_treatment_rate: float
    mean_predicted_uplift: float
    estimated_incremental_conversions: float


class UpliftEvaluation(BaseModel):
    """Held-out evaluation metrics and limitations for the T-learner model."""

    model_type: str
    features_used: list[str]
    train_samples: int
    test_samples: int
    control_roc_auc: float | None = None
    treatment_roc_auc: float | None = None
    control_brier_score: float | None = None
    treatment_brier_score: float | None = None
    mean_predicted_uplift_test: float
    observed_ate_test: float
    top_decile_observed_uplift: float | None = None
    bottom_decile_observed_uplift: float | None = None
    limitations: list[str]


class UpliftResponse(BaseModel):
    """Response model for GET /results/uplift."""

    experiment_name: str
    evaluation: UpliftEvaluation
    segment_uplift: list[UpliftSegmentEstimate]


class RecommendationResponse(BaseModel):
    """Structured business recommendation from computed statistical & segment evidence."""

    experiment_name: str
    decision: str = Field(
        description=(
            "SHIP / SCALE | DO NOT SHIP | TARGETED ROLLOUT | INCONCLUSIVE | INVESTIGATE EXPERIMENT"
        )
    )
    headline: str
    reasoning: list[str]
    statistical_evidence: list[str]
    best_performing_segments: list[str]
    risks_and_limitations: list[str]
    suggested_next_action: str


class SimulateResponse(BaseModel):
    """Response model for POST /simulate."""

    filename: str
    rows_processed: int
    summary: SummaryResponse
    segments: SegmentsResponse
    recommendation: RecommendationResponse
