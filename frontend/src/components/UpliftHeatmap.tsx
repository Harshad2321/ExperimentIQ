import { Info } from "lucide-react";
import type { UpliftResponse } from "../types/api";

interface UpliftHeatmapProps {
  data: UpliftResponse;
}

const DIMENSION_LABELS: Record<string, string> = {
  channel: "Marketing Channel",
  customer_type: "Customer Type",
  history_segment: "Historical Spend",
  previous_purchase_behavior: "Previous Purchase Behavior",
  recency_group: "Recency Group",
};

function heatColor(uplift: number, maxUplift: number): string {
  if (uplift <= 0) return "bg-rose-50 border-rose-200 text-rose-800";
  const ratio = maxUplift > 0 ? uplift / maxUplift : 0;
  if (ratio >= 0.75) return "bg-blue-700 border-blue-800 text-white";
  if (ratio >= 0.5) return "bg-blue-500 border-blue-600 text-white";
  if (ratio >= 0.25) return "bg-blue-200 border-blue-300 text-slate-900";
  return "bg-blue-50 border-blue-200 text-slate-800";
}

export function UpliftHeatmap({ data }: UpliftHeatmapProps) {
  const { evaluation, segment_uplift } = data;
  const maxUplift = Math.max(...segment_uplift.map((s) => s.mean_predicted_uplift), 0.001);

  const grouped = segment_uplift.reduce<Record<string, typeof segment_uplift>>((acc, item) => {
    if (!acc[item.dimension]) acc[item.dimension] = [];
    acc[item.dimension].push(item);
    return acc;
  }, {});

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-5">
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            T-Learner Uplift Analysis &amp; Segment Heatmap
          </h2>
          <p className="text-xs text-slate-500">
            Estimated conditional average treatment effect P(Y=1 | Treatment, X) - P(Y=1 | Control, X)
            using pre-treatment features only
          </p>
        </div>
        <div className="text-xs text-slate-600 bg-slate-100 px-3 py-1.5 rounded-lg border border-slate-200">
          Model: <span className="font-semibold text-slate-900">{evaluation.model_type}</span>
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
          <div className="text-[11px] text-slate-500 uppercase font-medium">Held-Out Split</div>
          <div className="text-sm font-semibold text-slate-900 mt-1">
            {evaluation.train_samples.toLocaleString()} train /{" "}
            {evaluation.test_samples.toLocaleString()} test
          </div>
        </div>
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
          <div className="text-[11px] text-slate-500 uppercase font-medium">Test Mean Uplift vs ATE</div>
          <div className="text-sm font-semibold text-slate-900 mt-1">
            {(evaluation.mean_predicted_uplift_test * 100).toFixed(2)}% vs{" "}
            {(evaluation.observed_ate_test * 100).toFixed(2)}%
          </div>
        </div>
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
          <div className="text-[11px] text-slate-500 uppercase font-medium">Outcome ROC-AUC (C / T)</div>
          <div className="text-sm font-semibold text-slate-900 mt-1">
            {evaluation.control_roc_auc?.toFixed(3) ?? "N/A"} /{" "}
            {evaluation.treatment_roc_auc?.toFixed(3) ?? "N/A"}
          </div>
        </div>
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
          <div className="text-[11px] text-slate-500 uppercase font-medium">Top Decile Observed Lift</div>
          <div className="text-sm font-semibold text-emerald-700 mt-1">
            {evaluation.top_decile_observed_uplift !== null
              ? `+${(evaluation.top_decile_observed_uplift * 100).toFixed(2)}%`
              : "N/A"}
          </div>
        </div>
      </div>

      <div className="space-y-4">
        {Object.entries(grouped).map(([dim, items]) => (
          <div key={dim}>
            <div className="text-xs font-semibold text-slate-700 uppercase tracking-wider mb-2">
              {DIMENSION_LABELS[dim] || dim}
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
              {items.map((item) => (
                <div
                  key={`${item.dimension}-${item.segment}`}
                  className={`rounded-lg border p-3 transition-colors ${heatColor(
                    item.mean_predicted_uplift,
                    maxUplift
                  )}`}
                >
                  <div className="text-xs font-semibold truncate" title={item.segment}>
                    {item.segment}
                  </div>
                  <div className="mt-1 text-lg font-bold">
                    {item.mean_predicted_uplift >= 0 ? "+" : ""}
                    {(item.mean_predicted_uplift * 100).toFixed(2)}%
                  </div>
                  <div className="mt-1 text-[11px] opacity-90 flex justify-between">
                    <span>n={item.customer_count.toLocaleString()}</span>
                    <span>+{item.estimated_incremental_conversions.toFixed(1)} conv</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-600 space-y-1.5">
        <div className="font-semibold text-slate-800 flex items-center gap-1.5">
          <Info className="h-4 w-4 text-slate-500" />
          <span>Causal Inference &amp; Uplift Evaluation Limitations</span>
        </div>
        <ul className="list-disc pl-5 space-y-1">
          {evaluation.limitations.map((lim) => (
            <li key={lim}>{lim}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}
