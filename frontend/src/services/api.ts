import axios from "axios";

import type {
  ExperimentSummary,
  HealthResponse,
  RecommendationResponse,
  SegmentsResponse,
  SimulateResponse,
  SummaryResponse,
  UpliftResponse,
} from "../types/api";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
});

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>("/health");
  return data;
}

export async function fetchExperiments(): Promise<ExperimentSummary[]> {
  const { data } = await apiClient.get<ExperimentSummary[]>("/experiments");
  return data;
}

export async function fetchSummary(expectedRatio?: number): Promise<SummaryResponse> {
  const params =
    expectedRatio !== undefined ? { expected_treatment_ratio: expectedRatio } : undefined;
  const { data } = await apiClient.get<SummaryResponse>("/results/summary", { params });
  return data;
}

export async function fetchSegments(): Promise<SegmentsResponse> {
  const { data } = await apiClient.get<SegmentsResponse>("/results/segments");
  return data;
}

export async function fetchUplift(): Promise<UpliftResponse> {
  const { data } = await apiClient.get<UpliftResponse>("/results/uplift");
  return data;
}

export async function fetchRecommendation(
  expectedRatio?: number
): Promise<RecommendationResponse> {
  const params =
    expectedRatio !== undefined ? { expected_treatment_ratio: expectedRatio } : undefined;
  const { data } = await apiClient.get<RecommendationResponse>("/results/recommendation", {
    params,
  });
  return data;
}

export async function refreshAnalysis(): Promise<SummaryResponse> {
  const { data } = await apiClient.post<SummaryResponse>("/results/refresh");
  return data;
}

export async function simulateCsv(
  file: File,
  expectedTreatmentRatio: number = 0.5
): Promise<SimulateResponse> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("expected_treatment_ratio", String(expectedTreatmentRatio));
  const { data } = await apiClient.post<SimulateResponse>("/simulate", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}
