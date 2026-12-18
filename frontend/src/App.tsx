import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, Loader2, RefreshCw } from "lucide-react";

import { ConversionChart } from "./components/ConversionChart";
import { CsvSimulator } from "./components/CsvSimulator";
import { DatasetAndExperimentInfo } from "./components/DatasetAndExperimentInfo";
import { KpiGrid } from "./components/KpiGrid";
import { RecommendationPanel } from "./components/RecommendationPanel";
import { SegmentExplorer } from "./components/SegmentExplorer";
import { Sidebar } from "./components/Sidebar";
import { StatisticalRigour } from "./components/StatisticalRigour";
import { UpliftHeatmap } from "./components/UpliftHeatmap";
import {
  fetchExperiments,
  fetchRecommendation,
  fetchSegments,
  fetchSummary,
  fetchUplift,
  refreshAnalysis,
} from "./services/api";
import type {
  ExperimentSummary,
  RecommendationResponse,
  SegmentsResponse,
  SummaryResponse,
  UpliftResponse,
} from "./types/api";

export default function App() {
  const [activeSection, setActiveSection] = useState<string>("overview");
  const [experiment, setExperiment] = useState<ExperimentSummary | null>(null);
  const [summary, setSummary] = useState<SummaryResponse | null>(null);
  const [segments, setSegments] = useState<SegmentsResponse | null>(null);
  const [uplift, setUplift] = useState<UpliftResponse | null>(null);
  const [recommendation, setRecommendation] = useState<RecommendationResponse | null>(null);

  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const fetchAndSetAll = useCallback(async () => {
    const [expList, sumRes, segRes, upRes, recRes] = await Promise.all([
      fetchExperiments(),
      fetchSummary(),
      fetchSegments(),
      fetchUplift(),
      fetchRecommendation(),
    ]);
    setExperiment(expList[0] ?? null);
    setSummary(sumRes);
    setSegments(segRes);
    setUplift(upRes);
    setRecommendation(recRes);
  }, []);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      await fetchAndSetAll();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          err?.message ||
          "Unable to load analytics from the ExperimentIQ API."
      );
    } finally {
      setLoading(false);
    }
  }, [fetchAndSetAll]);

  useEffect(() => {
    let active = true;
    async function init() {
      try {
        const [expList, sumRes, segRes, upRes, recRes] = await Promise.all([
          fetchExperiments(),
          fetchSummary(),
          fetchSegments(),
          fetchUplift(),
          fetchRecommendation(),
        ]);
        if (!active) return;
        setExperiment(expList[0] ?? null);
        setSummary(sumRes);
        setSegments(segRes);
        setUplift(upRes);
        setRecommendation(recRes);
      } catch (err: any) {
        if (!active) return;
        setError(
          err?.response?.data?.detail ||
            err?.message ||
            "Unable to load analytics from the ExperimentIQ API."
        );
      } finally {
        if (active) setLoading(false);
      }
    }
    void init();
    return () => {
      active = false;
    };
  }, []);

  async function handleRefreshAnalysis() {
    setRefreshing(true);
    setError(null);
    try {
      await refreshAnalysis();
      await loadAll();
    } catch (err: any) {
      setError(
        err?.response?.data?.detail || err?.message || "Failed to refresh analysis."
      );
    } finally {
      setRefreshing(false);
    }
  }

  function handleNavigate(sectionId: string) {
    setActiveSection(sectionId);
    const el = document.getElementById(sectionId);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col lg:flex-row">
      <Sidebar
        activeSection={activeSection}
        onNavigate={handleNavigate}
        experimentName={experiment?.name ?? "hillstrom_mens_email_vs_no_email"}
      />

      <main className="flex-1 lg:pl-64 min-w-0">
        <header className="sticky top-0 z-10 bg-white/95 backdrop-blur border-b border-slate-200 px-6 py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h1 className="text-lg font-semibold text-slate-900 tracking-tight">
              Marketing A/B Testing &amp; Causal Analytics
            </h1>
            <p className="text-xs text-slate-500">
              {experiment
                ? `${experiment.control_label} (Control) vs. ${experiment.treatment_label} (Treatment) — ${experiment.included_record_count.toLocaleString()} customers`
                : "Real-world randomized experiment analysis"}
            </p>
          </div>

          <button
            type="button"
            onClick={handleRefreshAnalysis}
            disabled={loading || refreshing}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 disabled:opacity-60 text-xs font-semibold text-slate-700 shadow-sm transition-colors self-start sm:self-auto"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`} />
            <span>{refreshing ? "Refreshing..." : "Refresh Analysis"}</span>
          </button>
        </header>

        <div className="p-6 max-w-7xl mx-auto space-y-6">
          {error && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 flex items-center justify-between gap-3 text-sm text-rose-800">
              <div className="flex items-center gap-2.5">
                <AlertTriangle className="h-5 w-5 text-rose-600 shrink-0" />
                <span>{error}</span>
              </div>
              <button
                type="button"
                onClick={loadAll}
                className="px-3 py-1.5 rounded-lg bg-rose-600 text-white text-xs font-semibold hover:bg-rose-700"
              >
                Retry
              </button>
            </div>
          )}

          {loading ? (
            <div className="bg-white rounded-xl border border-slate-200 p-12 flex flex-col items-center justify-center gap-3 text-slate-500">
              <Loader2 className="h-7 w-7 animate-spin text-blue-600" />
              <div className="text-sm font-medium">
                Loading ExperimentIQ statistical &amp; uplift results...
              </div>
            </div>
          ) : !summary || !segments || !uplift || !recommendation ? (
            <div className="bg-white rounded-xl border border-slate-200 p-12 text-center text-sm text-slate-500">
              No experiment results available. Ensure the backend is running and seeded.
            </div>
          ) : (
            <>
              <section id="overview" className="scroll-mt-20">
                <KpiGrid summary={summary} />
              </section>

              <section id="recommendation" className="scroll-mt-20">
                <RecommendationPanel recommendation={recommendation} />
              </section>

              <section id="conversion" className="scroll-mt-20">
                <ConversionChart summary={summary} />
              </section>

              <section id="significance" className="scroll-mt-20">
                <StatisticalRigour summary={summary} />
              </section>

              <section id="segments" className="scroll-mt-20">
                <SegmentExplorer data={segments} />
              </section>

              <section id="uplift" className="scroll-mt-20">
                <UpliftHeatmap data={uplift} />
              </section>

              {experiment && (
                <section id="dataset" className="scroll-mt-20">
                  <DatasetAndExperimentInfo experiment={experiment} />
                </section>
              )}

              <section id="simulator" className="scroll-mt-20">
                <CsvSimulator />
              </section>
            </>
          )}
        </div>
      </main>
    </div>
  );
}
