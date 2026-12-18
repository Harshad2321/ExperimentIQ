import { ArrowUpRight, Percent, Sigma, TrendingUp, Users } from "lucide-react";
import type { SummaryResponse } from "../types/api";

interface KpiGridProps {
  summary: SummaryResponse;
}

function fmtPct(v: number, digits = 2): string {
  return `${(v * 100).toFixed(digits)}%`;
}

function fmtPValue(p: number): string {
  if (p < 0.0001) return p.toExponential(2);
  return p.toFixed(4);
}

export function KpiGrid({ summary }: KpiGridProps) {
  const isPositive = summary.absolute_lift >= 0;

  const cards = [
    {
      label: "Total Participants",
      value: summary.total_users.toLocaleString(),
      sub: "Primary 2-arm sample",
      icon: Users,
      accent: "text-slate-700",
    },
    {
      label: "Control Participants",
      value: summary.control.users.toLocaleString(),
      sub: summary.control.raw_label,
      icon: Users,
      accent: "text-slate-600",
    },
    {
      label: "Treatment Participants",
      value: summary.treatment.users.toLocaleString(),
      sub: summary.treatment.raw_label,
      icon: Users,
      accent: "text-blue-600",
    },
    {
      label: "Control Conversion Rate",
      value: fmtPct(summary.control.conversion_rate),
      sub: `${summary.control.conversions.toLocaleString()} conversions`,
      icon: Percent,
      accent: "text-slate-700",
    },
    {
      label: "Treatment Conversion Rate",
      value: fmtPct(summary.treatment.conversion_rate),
      sub: `${summary.treatment.conversions.toLocaleString()} conversions`,
      icon: Percent,
      accent: "text-blue-600",
    },
    {
      label: "Absolute Conversion Lift",
      value: `${isPositive ? "+" : ""}${fmtPct(summary.absolute_lift)}`,
      sub: `95% CI [${fmtPct(summary.lift_ci_lower)}, ${fmtPct(summary.lift_ci_upper)}]`,
      icon: TrendingUp,
      accent: isPositive ? "text-emerald-600" : "text-rose-600",
    },
    {
      label: "Relative Lift",
      value: `${isPositive ? "+" : ""}${fmtPct(summary.relative_lift, 1)}`,
      sub: `Avg spend $${summary.control.avg_spend_per_user.toFixed(2)} -> $${summary.treatment.avg_spend_per_user.toFixed(2)}`,
      icon: ArrowUpRight,
      accent: isPositive ? "text-emerald-600" : "text-rose-600",
    },
    {
      label: "P-Value (Two-Sided Z)",
      value: fmtPValue(summary.z_p_value),
      sub: summary.statistically_significant ? "Significant at alpha = 0.05" : "Not significant (alpha = 0.05)",
      icon: Sigma,
      accent: summary.statistically_significant ? "text-purple-600" : "text-slate-600",
    },
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
      {cards.map((card) => {
        const Icon = card.icon;
        return (
          <div
            key={card.label}
            className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm flex flex-col justify-between"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-medium uppercase tracking-wide text-slate-500">
                {card.label}
              </span>
              <Icon className="h-4 w-4 text-slate-400" />
            </div>
            <div className={`mt-2 text-2xl font-semibold tracking-tight ${card.accent}`}>
              {card.value}
            </div>
            <div className="mt-1 text-xs text-slate-500">{card.sub}</div>
          </div>
        );
      })}
    </div>
  );
}
