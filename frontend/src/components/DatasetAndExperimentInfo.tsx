import { Check, Database, FlaskConical } from "lucide-react";
import type { ExperimentSummary } from "../types/api";

interface DatasetAndExperimentInfoProps {
  experiment: ExperimentSummary;
}

export function DatasetAndExperimentInfo({ experiment }: DatasetAndExperimentInfoProps) {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
        <div className="flex items-center gap-2">
          <Database className="h-4 w-4 text-blue-600" />
          <h2 className="text-base font-semibold text-slate-900">Dataset Information</h2>
        </div>

        <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-xs">
          <div>
            <dt className="text-slate-500">Dataset Source</dt>
            <dd className="font-medium text-slate-900 mt-0.5">{experiment.dataset_source}</dd>
          </div>
          <div>
            <dt className="text-slate-500">Original Record Count</dt>
            <dd className="font-medium text-slate-900 mt-0.5">
              {experiment.original_record_count.toLocaleString()}
            </dd>
          </div>
          <div>
            <dt className="text-slate-500">Included Experimental Groups</dt>
            <dd className="font-medium text-slate-900 mt-0.5">
              {experiment.control_label} vs. {experiment.treatment_label} (
              {experiment.included_record_count.toLocaleString()})
            </dd>
          </div>
          <div>
            <dt className="text-slate-500">Excluded Experimental Groups</dt>
            <dd className="font-medium text-slate-900 mt-0.5">
              {experiment.excluded_groups} ({experiment.excluded_record_count.toLocaleString()})
            </dd>
          </div>
          <div className="col-span-2">
            <dt className="text-slate-500">Last Analysis Timestamp</dt>
            <dd className="font-medium text-slate-900 mt-0.5">
              {experiment.last_analyzed_at
                ? new Date(experiment.last_analyzed_at).toLocaleString()
                : "Not yet computed"}
            </dd>
          </div>
        </dl>

        <div className="pt-2 border-t border-slate-100">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
            Data Quality Checks
          </div>
          <ul className="space-y-1 text-xs text-slate-600">
            {experiment.data_quality_checks.map((chk) => (
              <li key={chk} className="flex items-start gap-1.5">
                <Check className="h-3.5 w-3.5 text-emerald-600 shrink-0 mt-0.5" />
                <span>{chk}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
        <div className="flex items-center gap-2">
          <FlaskConical className="h-4 w-4 text-purple-600" />
          <h2 className="text-base font-semibold text-slate-900">Experiment Details</h2>
        </div>

        <dl className="space-y-2.5 text-xs">
          <div>
            <dt className="text-slate-500">Experiment Identifier</dt>
            <dd className="font-mono text-slate-900 mt-0.5">{experiment.name}</dd>
          </div>
          <div>
            <dt className="text-slate-500">Hypothesis</dt>
            <dd className="text-slate-800 mt-0.5 leading-relaxed">{experiment.hypothesis}</dd>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <dt className="text-slate-500">Control Arm</dt>
              <dd className="font-medium text-slate-900 mt-0.5">{experiment.control_label}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Treatment Arm</dt>
              <dd className="font-medium text-slate-900 mt-0.5">{experiment.treatment_label}</dd>
            </div>
          </div>
          <div>
            <dt className="text-slate-500">Primary &amp; Secondary Metrics</dt>
            <dd className="text-slate-800 mt-0.5">
              2-week purchase conversion rate (primary); average spend per user &amp; segment
              heterogeneous uplift (secondary).
            </dd>
          </div>
          <div>
            <dt className="text-slate-500">Unavailable Features (Documented)</dt>
            <dd className="text-slate-600 mt-0.5">
              {experiment.unavailable_features.join("; ")}
            </dd>
          </div>
        </dl>
      </div>
    </div>
  );
}
