import { AlertTriangle, CheckCircle2, HelpCircle, Target, XCircle } from "lucide-react";
import type { RecommendationResponse } from "../types/api";

interface RecommendationPanelProps {
  recommendation: RecommendationResponse;
}

const DECISION_STYLES: Record<
  RecommendationResponse["decision"],
  { bg: string; badge: string; icon: typeof CheckCircle2 }
> = {
  "SHIP / SCALE": {
    bg: "border-emerald-200 bg-emerald-50/40",
    badge: "bg-emerald-600 text-white",
    icon: CheckCircle2,
  },
  "DO NOT SHIP": {
    bg: "border-rose-200 bg-rose-50/40",
    badge: "bg-rose-600 text-white",
    icon: XCircle,
  },
  "TARGETED ROLLOUT": {
    bg: "border-purple-200 bg-purple-50/40",
    badge: "bg-purple-600 text-white",
    icon: Target,
  },
  INCONCLUSIVE: {
    bg: "border-slate-300 bg-slate-50",
    badge: "bg-slate-600 text-white",
    icon: HelpCircle,
  },
  "INVESTIGATE EXPERIMENT": {
    bg: "border-amber-300 bg-amber-50/50",
    badge: "bg-amber-600 text-white",
    icon: AlertTriangle,
  },
};

export function RecommendationPanel({ recommendation }: RecommendationPanelProps) {
  const style = DECISION_STYLES[recommendation.decision] || DECISION_STYLES.INCONCLUSIVE;
  const Icon = style.icon;

  return (
    <div className={`rounded-xl border p-6 shadow-sm ${style.bg}`}>
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-center gap-3">
          <span
            className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold tracking-wide ${style.badge}`}
          >
            <Icon className="h-3.5 w-3.5" />
            {recommendation.decision}
          </span>
          <h2 className="text-base font-semibold text-slate-900">Business Recommendation</h2>
        </div>
      </div>

      <p className="mt-3 text-sm font-semibold text-slate-900">{recommendation.headline}</p>

      <div className="mt-4 grid grid-cols-1 lg:grid-cols-2 gap-4 text-xs">
        <div className="bg-white rounded-lg border border-slate-200 p-4 space-y-2">
          <div className="font-semibold text-slate-800 uppercase tracking-wider text-[11px]">
            Why This Decision Was Made
          </div>
          <ul className="list-disc pl-4 space-y-1 text-slate-600">
            {recommendation.reasoning.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        </div>

        <div className="bg-white rounded-lg border border-slate-200 p-4 space-y-2">
          <div className="font-semibold text-slate-800 uppercase tracking-wider text-[11px]">
            Statistical Evidence
          </div>
          <ul className="list-disc pl-4 space-y-1 text-slate-600">
            {recommendation.statistical_evidence.map((e) => (
              <li key={e}>{e}</li>
            ))}
          </ul>
        </div>

        <div className="bg-white rounded-lg border border-slate-200 p-4 space-y-2">
          <div className="font-semibold text-slate-800 uppercase tracking-wider text-[11px]">
            Best-Performing Segments
          </div>
          {recommendation.best_performing_segments.length > 0 ? (
            <ul className="list-disc pl-4 space-y-1 text-slate-600">
              {recommendation.best_performing_segments.map((s) => (
                <li key={s}>{s}</li>
              ))}
            </ul>
          ) : (
            <p className="text-slate-500">No sufficiently powered positive segments identified.</p>
          )}
        </div>

        <div className="bg-white rounded-lg border border-slate-200 p-4 space-y-2">
          <div className="font-semibold text-slate-800 uppercase tracking-wider text-[11px]">
            Risks &amp; Limitations
          </div>
          <ul className="list-disc pl-4 space-y-1 text-slate-600">
            {recommendation.risks_and_limitations.map((lim) => (
              <li key={lim}>{lim}</li>
            ))}
          </ul>
        </div>
      </div>

      <div className="mt-4 bg-white rounded-lg border border-slate-200 px-4 py-3 text-xs text-slate-700">
        <span className="font-semibold text-slate-900">Suggested Next Action: </span>
        {recommendation.suggested_next_action}
      </div>
    </div>
  );
}
