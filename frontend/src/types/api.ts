export interface HealthResponse {
  status: string;
  database: string;
  experiment: string | null;
  included_users: number;
  original_records: number;
}

export interface ExperimentSummary {
  id: number;
  name: string;
  hypothesis: string;
  description: string;
  dataset_source: string;
  control_label: string;
  treatment_label: string;
  excluded_groups: string;
  original_record_count: number;
  included_record_count: number;
  excluded_record_count: number;
  expected_treatment_ratio: number;
  created_at: string;
  unavailable_features: string[];
  data_quality_checks: string[];
  last_analyzed_at: string | null;
}

export interface VariantMetrics {
  variant: string;
  raw_label: string;
  users: number;
  conversions: number;
  conversion_rate: number;
  ci_lower: number;
  ci_upper: number;
  total_spend: number;
  avg_spend_per_user: number;
}

export interface SRMCheck {
  expected_treatment_ratio: number;
  observed_treatment_ratio: number;
  chi2_statistic: number;
  p_value: number;
  srm_detected: boolean;
  note: string;
}

export interface PowerAnalysis {
  alpha: number;
  target_power: number;
  achieved_power: number;
  mde_absolute: number;
  mde_relative: number;
}

export interface SummaryResponse {
  experiment_id: number;
  experiment_name: string;
  dataset_source: string;
  total_users: number;
  control: VariantMetrics;
  treatment: VariantMetrics;
  absolute_lift: number;
  relative_lift: number;
  lift_ci_lower: number;
  lift_ci_upper: number;
  z_statistic: number;
  z_p_value: number;
  chi2_statistic: number;
  chi2_p_value: number;
  statistically_significant: boolean;
  practically_significant: boolean;
  practical_lift_threshold: number;
  srm: SRMCheck;
  power: PowerAnalysis;
  computed_at: string | null;
}

export interface SegmentResult {
  dimension: string;
  segment: string;
  control_users: number;
  control_conversions: number;
  control_rate: number;
  treatment_users: number;
  treatment_conversions: number;
  treatment_rate: number;
  absolute_lift: number;
  relative_lift: number;
  lift_ci_lower: number;
  lift_ci_upper: number;
  z_statistic: number;
  z_p_value: number;
  adjusted_p_value: number;
  statistically_significant: boolean;
  is_reliable: boolean;
  reliability_note: string | null;
}

export interface SegmentsResponse {
  experiment_name: string;
  dimensions: string[];
  min_segment_sample_size: number;
  segments: SegmentResult[];
}

export interface UpliftSegmentEstimate {
  dimension: string;
  segment: string;
  customer_count: number;
  predicted_control_rate: number;
  predicted_treatment_rate: number;
  mean_predicted_uplift: number;
  estimated_incremental_conversions: number;
}

export interface UpliftEvaluation {
  model_type: string;
  features_used: string[];
  train_samples: number;
  test_samples: number;
  control_roc_auc: number | null;
  treatment_roc_auc: number | null;
  control_brier_score: number | null;
  treatment_brier_score: number | null;
  mean_predicted_uplift_test: number;
  observed_ate_test: number;
  top_decile_observed_uplift: number | null;
  bottom_decile_observed_uplift: number | null;
  limitations: string[];
}

export interface UpliftResponse {
  experiment_name: string;
  evaluation: UpliftEvaluation;
  segment_uplift: UpliftSegmentEstimate[];
}

export interface RecommendationResponse {
  experiment_name: string;
  decision:
    | "SHIP / SCALE"
    | "DO NOT SHIP"
    | "TARGETED ROLLOUT"
    | "INCONCLUSIVE"
    | "INVESTIGATE EXPERIMENT";
  headline: string;
  reasoning: string[];
  statistical_evidence: string[];
  best_performing_segments: string[];
  risks_and_limitations: string[];
  suggested_next_action: string;
}

export interface SimulateResponse {
  filename: string;
  rows_processed: number;
  summary: SummaryResponse;
  segments: SegmentsResponse;
  recommendation: RecommendationResponse;
}
