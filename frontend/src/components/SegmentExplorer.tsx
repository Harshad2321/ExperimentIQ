import { useMemo, useState } from "react";
import { AlertCircle } from "lucide-react";
import type { SegmentsResponse } from "../types/api";

interface SegmentExplorerProps {
  data: SegmentsResponse;
}

const DIMENSION_LABELS: Record<string, string> = {
  channel: "Marketing Channel",
  customer_type: "Customer Type (New vs Returning)",
  history_segment: "Historical Spending Segment",
  previous_purchase_behavior: "Previous Purchase Behavior",
  recency_group: "Customer Recency Group",
};

export function SegmentExplorer({ data }: SegmentExplorerProps) {
  const [dimensionFilter, setDimensionFilter] = useState<string>("all");
  const [channelFilter, setChannelFilter] = useState<string>("all");
  const [customerTypeFilter, setCustomerTypeFilter] = useState<string>("all");
  const [historyFilter, setHistoryFilter] = useState<string>("all");

  const channelOptions = useMemo(
    () => data.segments.filter((s) => s.dimension === "channel").map((s) => s.segment),
    [data.segments]
  );
  const customerTypeOptions = useMemo(
    () => data.segments.filter((s) => s.dimension === "customer_type").map((s) => s.segment),
    [data.segments]
  );
  const historyOptions = useMemo(
    () => data.segments.filter((s) => s.dimension === "history_segment").map((s) => s.segment),
    [data.segments]
  );

  const filtered = useMemo(() => {
    return data.segments.filter((s) => {
      if (dimensionFilter !== "all" && s.dimension !== dimensionFilter) return false;
      if (channelFilter !== "all" && s.dimension === "channel" && s.segment !== channelFilter)
        return false;
      if (
        customerTypeFilter !== "all" &&
        s.dimension === "customer_type" &&
        s.segment !== customerTypeFilter
      )
        return false;
      if (
        historyFilter !== "all" &&
        s.dimension === "history_segment" &&
        s.segment !== historyFilter
      )
        return false;
      return true;
    });
  }, [data.segments, dimensionFilter, channelFilter, customerTypeFilter, historyFilter]);

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3 mb-4">
        <div>
          <h2 className="text-base font-semibold text-slate-900">Segment Explorer</h2>
          <p className="text-xs text-slate-500">
            Subgroup breakdown with Holm-Bonferroni adjusted p-values (minimum reliable sample:{" "}
            {data.min_segment_sample_size} users)
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <select
            aria-label="Filter by dimension"
            value={dimensionFilter}
            onChange={(e) => setDimensionFilter(e.target.value)}
            className="text-xs rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-slate-700"
          >
            <option value="all">All Dimensions</option>
            {data.dimensions.map((d) => (
              <option key={d} value={d}>
                {DIMENSION_LABELS[d] || d}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter channel"
            value={channelFilter}
            onChange={(e) => setChannelFilter(e.target.value)}
            className="text-xs rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-slate-700"
          >
            <option value="all">Channel: All</option>
            {channelOptions.map((opt) => (
              <option key={opt} value={opt}>
                {opt}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter customer type"
            value={customerTypeFilter}
            onChange={(e) => setCustomerTypeFilter(e.target.value)}
            className="text-xs rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-slate-700"
          >
            <option value="all">Customer Type: All</option>
            {customerTypeOptions.map((opt) => (
              <option key={opt} value={opt}>
                {opt}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter historical spend"
            value={historyFilter}
            onChange={(e) => setHistoryFilter(e.target.value)}
            className="text-xs rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-slate-700"
          >
            <option value="all">Spend Segment: All</option>
            {historyOptions.map((opt) => (
              <option key={opt} value={opt}>
                {opt}
              </option>
            ))}
          </select>
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="text-sm text-slate-500 py-8 text-center">
          No segments match the selected filters.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 uppercase tracking-wider text-[11px]">
                <th className="py-2.5 pr-3 font-semibold">Segment</th>
                <th className="py-2.5 px-3 font-semibold">Group Sizes (C / T)</th>
                <th className="py-2.5 px-3 font-semibold">Control Conv.</th>
                <th className="py-2.5 px-3 font-semibold">Treatment Conv.</th>
                <th className="py-2.5 px-3 font-semibold">Absolute Lift</th>
                <th className="py-2.5 px-3 font-semibold">Relative Lift</th>
                <th className="py-2.5 px-3 font-semibold">P-Value (Adj.)</th>
                <th className="py-2.5 pl-3 font-semibold">95% Lift CI</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.map((row) => {
                const pos = row.absolute_lift >= 0;
                return (
                  <tr
                    key={`${row.dimension}-${row.segment}`}
                    className={`hover:bg-slate-50/80 ${!row.is_reliable ? "opacity-75" : ""}`}
                  >
                    <td className="py-2.5 pr-3">
                      <div className="font-medium text-slate-900">{row.segment}</div>
                      <div className="text-[11px] text-slate-500">
                        {DIMENSION_LABELS[row.dimension] || row.dimension}
                      </div>
                      {!row.is_reliable && (
                        <div className="inline-flex items-center gap-1 mt-0.5 text-[10px] text-amber-700 bg-amber-50 border border-amber-200 px-1.5 py-0.5 rounded">
                          <AlertCircle className="h-3 w-3" />
                          Low sample
                        </div>
                      )}
                    </td>
                    <td className="py-2.5 px-3 text-slate-700 whitespace-nowrap">
                      {row.control_users.toLocaleString()} / {row.treatment_users.toLocaleString()}
                    </td>
                    <td className="py-2.5 px-3 text-slate-700">
                      {(row.control_rate * 100).toFixed(2)}%
                    </td>
                    <td className="py-2.5 px-3 text-slate-700 font-medium">
                      {(row.treatment_rate * 100).toFixed(2)}%
                    </td>
                    <td
                      className={`py-2.5 px-3 font-semibold ${
                        pos ? "text-emerald-600" : "text-rose-600"
                      }`}
                    >
                      {pos ? "+" : ""}
                      {(row.absolute_lift * 100).toFixed(2)}%
                    </td>
                    <td
                      className={`py-2.5 px-3 ${pos ? "text-emerald-600" : "text-rose-600"}`}
                    >
                      {pos ? "+" : ""}
                      {(row.relative_lift * 100).toFixed(1)}%
                    </td>
                    <td className="py-2.5 px-3 text-slate-700 whitespace-nowrap">
                      <div>
                        {row.z_p_value < 0.0001
                          ? row.z_p_value.toExponential(2)
                          : row.z_p_value.toFixed(4)}
                      </div>
                      <div className="text-[10px] text-slate-400">
                        adj:{" "}
                        {row.adjusted_p_value < 0.0001
                          ? row.adjusted_p_value.toExponential(2)
                          : row.adjusted_p_value.toFixed(4)}
                      </div>
                    </td>
                    <td className="py-2.5 pl-3 text-slate-600 whitespace-nowrap">
                      [{(row.lift_ci_lower * 100).toFixed(2)}%,{" "}
                      {(row.lift_ci_upper * 100).toFixed(2)}%]
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
