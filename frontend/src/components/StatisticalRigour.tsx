import { AlertTriangle, CheckCircle2, Info } from "lucide-react";
import type { SummaryResponse } from "../types/api";

interface StatisticalRigourProps {
  summary: SummaryResponse;
}

export function StatisticalRigour({ summary }: StatisticalRigourProps) {
  const rows = [
    {
      metric: "Two-Proportion Z-Statistic",
      value: summary.z_statistic.toFixed(4),
      explanation:
        "Measures how many standard errors the treatment-control conversion difference lies from zero.",
    },
    {
      metric: "P-Value (Z-Test)",
      value: summary.z_p_value < 0.0001 ? summary.z_p_value.toExponential(2) : summary.z_p_value.toFixed(4),
      explanation:
        "Probability of observing a lift at least this extreme if the true treatment effect were zero.",
    },
    {
      metric: "95% Confidence Interval (Lift)",
      value: `[${(summary.lift_ci_lower * 100).toFixed(2)}%, ${(summary.lift_ci_upper * 100).toFixed(2)}%]`,
      explanation:
        "Range of plausible true absolute conversion lift values; intervals excluding 0% indicate statistical significance.",
    },
    {
      metric: "Chi-Square Independence",
      value: `${summary.chi2_statistic.toFixed(2)} (p=${
        summary.chi2_p_value < 0.0001
          ? summary.chi2_p_value.toExponential(2)
          : summary.chi2_p_value.toFixed(4)
      })`,
      explanation:
        "Non-parametric contingency test confirming conversion rates differ across assignment arms.",
    },
    {
      metric: "Achieved Statistical Power",
      value: `${(summary.power.achieved_power * 100).toFixed(1)}%`,
      explanation:
        "Probability the test detects an effect of the observed magnitude (target is typically >= 80%).",
    },
    {
      metric: "Minimum Detectable Effect (MDE)",
      value: `${(summary.power.mde_absolute * 100).toFixed(2)}% abs (${(summary.power.mde_relative * 100).toFixed(1)}% rel)`,
      explanation:
        "Smallest lift detectable with 80% power at alpha=0.05 given the current sample size and baseline rate.",
    },
  ];

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Statistical Rigor &amp; Experiment Health
          </h2>
          <p className="text-xs text-slate-500">
            Distinguishing statistical significance from practical business significance (threshold:{" "}
            {(summary.practical_lift_threshold * 100).toFixed(2)}%)
          </p>
        </div>

        <div
          className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold border ${
            summary.srm.srm_detected
              ? "bg-rose-50 text-rose-700 border-rose-200"
              : "bg-emerald-50 text-emerald-700 border-emerald-200"
          }`}
        >
          {summary.srm.srm_detected ? (
            <AlertTriangle className="h-4 w-4" />
          ) : (
            <CheckCircle2 className="h-4 w-4" />
          )}
          <span>
            {summary.srm.srm_detected
              ? "SRM Detected"
              : `SRM Passed (p=${summary.srm.p_value.toFixed(4)})`}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {rows.map((row) => (
          <div
            key={row.metric}
            className="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-medium text-slate-600">{row.metric}</span>
              <span className="text-sm font-semibold text-slate-900">{row.value}</span>
            </div>
            <p className="mt-1.5 text-xs text-slate-500 leading-relaxed flex items-start gap-1.5">
              <Info className="h-3.5 w-3.5 text-slate-400 shrink-0 mt-0.5" />
              <span>{row.explanation}</span>
            </p>
          </div>
        ))}
      </div>

      <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-600">
        <span className="font-semibold text-slate-800">SRM Check Detail:</span>{" "}
        {summary.srm.note}
      </div>
    </div>
  );
}
