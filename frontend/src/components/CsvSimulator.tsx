import { useState } from "react";
import { FileUp, Loader2 } from "lucide-react";
import { simulateCsv } from "../services/api";
import type { SimulateResponse } from "../types/api";

export function CsvSimulator() {
  const [file, setFile] = useState<File | null>(null);
  const [expectedRatio, setExpectedRatio] = useState<string>("0.5");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<SimulateResponse | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) {
      setError("Please select a CSV file to simulate.");
      return;
    }
    const ratioNum = Number(expectedRatio);
    if (Number.isNaN(ratioNum) || ratioNum <= 0 || ratioNum >= 1) {
      setError("Expected treatment ratio must be between 0 and 1 (e.g. 0.5).");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const resp = await simulateCsv(file, ratioNum);
      setResult(resp);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail || err?.message || "Failed to analyze uploaded CSV."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
      <div>
        <h2 className="text-base font-semibold text-slate-900">
          Custom Experiment CSV Simulator
        </h2>
        <p className="text-xs text-slate-500 mt-0.5">
          Upload a CSV with required columns <code className="font-mono">variant</code> and{" "}
          <code className="font-mono">converted</code> (optional:{" "}
          <code className="font-mono">channel</code>,{" "}
          <code className="font-mono">customer_type</code>,{" "}
          <code className="font-mono">history_segment</code>). Simulation runs in-memory without
          overwriting the persisted Hillstrom experiment.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="flex flex-col sm:flex-row items-start sm:items-end gap-3">
        <div className="flex-1 w-full">
          <label className="block text-xs font-medium text-slate-700 mb-1">
            Experiment CSV File
          </label>
          <input
            type="file"
            accept=".csv,text/csv"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="block w-full text-xs text-slate-600 file:mr-3 file:py-2 file:px-3 file:rounded-lg file:border file:border-slate-300 file:text-xs file:font-medium file:bg-slate-50 file:text-slate-700 hover:file:bg-slate-100"
          />
        </div>

        <div className="w-full sm:w-44">
          <label className="block text-xs font-medium text-slate-700 mb-1">
            Expected Treatment Ratio
          </label>
          <input
            type="number"
            step="0.01"
            min="0.05"
            max="0.95"
            value={expectedRatio}
            onChange={(e) => setExpectedRatio(e.target.value)}
            className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs text-slate-900"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-xs font-semibold transition-colors"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileUp className="h-4 w-4" />}
          <span>{loading ? "Analyzing..." : "Run Simulation"}</span>
        </button>
      </form>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-700">
          {error}
        </div>
      )}

      {result && (
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-3 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="font-semibold text-slate-900">
              Simulation Result: {result.filename} ({result.rows_processed.toLocaleString()} rows)
            </div>
            <span className="px-2.5 py-1 rounded-full bg-slate-900 text-white font-semibold text-[11px]">
              {result.recommendation.decision}
            </span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div>
              <div className="text-slate-500">Control Conv.</div>
              <div className="font-semibold text-slate-900">
                {(result.summary.control.conversion_rate * 100).toFixed(2)}%
              </div>
            </div>
            <div>
              <div className="text-slate-500">Treatment Conv.</div>
              <div className="font-semibold text-slate-900">
                {(result.summary.treatment.conversion_rate * 100).toFixed(2)}%
              </div>
            </div>
            <div>
              <div className="text-slate-500">Absolute Lift</div>
              <div className="font-semibold text-slate-900">
                {result.summary.absolute_lift >= 0 ? "+" : ""}
                {(result.summary.absolute_lift * 100).toFixed(2)}%
              </div>
            </div>
            <div>
              <div className="text-slate-500">P-Value (Z-Test)</div>
              <div className="font-semibold text-slate-900">
                {result.summary.z_p_value < 0.0001
                  ? result.summary.z_p_value.toExponential(2)
                  : result.summary.z_p_value.toFixed(4)}
              </div>
            </div>
          </div>
          <div className="text-slate-700">{result.recommendation.headline}</div>
        </div>
      )}
    </div>
  );
}
