import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ErrorBar,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { SummaryResponse } from "../types/api";

interface ConversionChartProps {
  summary: SummaryResponse;
}

export function ConversionChart({ summary }: ConversionChartProps) {
  const data = [
    {
      name: `Control (${summary.control.raw_label})`,
      ratePct: Number((summary.control.conversion_rate * 100).toFixed(4)),
      errorLow: Number(
        ((summary.control.conversion_rate - summary.control.ci_lower) * 100).toFixed(4)
      ),
      errorHigh: Number(
        ((summary.control.ci_upper - summary.control.conversion_rate) * 100).toFixed(4)
      ),
      ciLowerPct: (summary.control.ci_lower * 100).toFixed(2),
      ciUpperPct: (summary.control.ci_upper * 100).toFixed(2),
      users: summary.control.users,
      conversions: summary.control.conversions,
      color: "#64748b",
    },
    {
      name: `Treatment (${summary.treatment.raw_label})`,
      ratePct: Number((summary.treatment.conversion_rate * 100).toFixed(4)),
      errorLow: Number(
        ((summary.treatment.conversion_rate - summary.treatment.ci_lower) * 100).toFixed(4)
      ),
      errorHigh: Number(
        ((summary.treatment.ci_upper - summary.treatment.conversion_rate) * 100).toFixed(4)
      ),
      ciLowerPct: (summary.treatment.ci_lower * 100).toFixed(2),
      ciUpperPct: (summary.treatment.ci_upper * 100).toFixed(2),
      users: summary.treatment.users,
      conversions: summary.treatment.conversions,
      color: "#2563eb",
    },
  ];

  const chartData = data.map((d) => ({
    ...d,
    ciError: [d.errorLow, d.errorHigh],
  }));

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mb-4">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Conversion Rate by Variant
          </h2>
          <p className="text-xs text-slate-500">
            2-week purchase conversion rate with 95% Wilson score confidence intervals
          </p>
        </div>
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs font-medium text-emerald-700">
          Absolute Lift: {summary.absolute_lift >= 0 ? "+" : ""}
          {(summary.absolute_lift * 100).toFixed(2)}% ({summary.relative_lift >= 0 ? "+" : ""}
          {(summary.relative_lift * 100).toFixed(1)}% rel)
        </div>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 16, right: 24, left: 8, bottom: 8 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
            <XAxis dataKey="name" tick={{ fill: "#475569", fontSize: 12 }} />
            <YAxis
              tickFormatter={(v) => `${Number(v).toFixed(2)}%`}
              tick={{ fill: "#475569", fontSize: 12 }}
              width={64}
            />
            <Tooltip
              cursor={{ fill: "#f8fafc" }}
              content={({ active, payload }) => {
                if (!active || !payload?.length) return null;
                const item = payload[0].payload;
                return (
                  <div className="bg-slate-900 text-white text-xs rounded-lg p-3 shadow-lg space-y-1">
                    <div className="font-semibold">{item.name}</div>
                    <div>Conversion Rate: {item.ratePct.toFixed(2)}%</div>
                    <div>
                      95% Wilson CI: [{item.ciLowerPct}%, {item.ciUpperPct}%]
                    </div>
                    <div>
                      Conversions: {item.conversions.toLocaleString()} /{" "}
                      {item.users.toLocaleString()}
                    </div>
                  </div>
                );
              }}
            />
            <Bar dataKey="ratePct" radius={[6, 6, 0, 0]} maxBarSize={96}>
              {chartData.map((entry) => (
                <Cell key={entry.name} fill={entry.color} />
              ))}
              <ErrorBar dataKey="ciError" width={6} strokeWidth={2} stroke="#0f172a" />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
