import {
  Activity,
  BarChart3,
  CheckCircle2,
  Database,
  FileSpreadsheet,
  FlaskConical,
  Grid3X3,
  Layers,
  ShieldCheck,
} from "lucide-react";

interface SidebarProps {
  activeSection: string;
  onNavigate: (sectionId: string) => void;
  experimentName: string;
}

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: Activity },
  { id: "conversion", label: "Conversion Analysis", icon: BarChart3 },
  { id: "significance", label: "Statistical Rigor", icon: ShieldCheck },
  { id: "segments", label: "Segment Explorer", icon: Layers },
  { id: "uplift", label: "Uplift Analysis", icon: Grid3X3 },
  { id: "recommendation", label: "Recommendation", icon: CheckCircle2 },
  { id: "dataset", label: "Dataset & Provenance", icon: Database },
  { id: "simulator", label: "CSV Simulator", icon: FileSpreadsheet },
];

export function Sidebar({ activeSection, onNavigate, experimentName }: SidebarProps) {
  return (
    <aside className="w-full lg:w-64 lg:fixed lg:inset-y-0 lg:left-0 bg-slate-900 text-slate-100 flex flex-col border-b lg:border-b-0 lg:border-r border-slate-800 z-20">
      <div className="px-5 py-5 border-b border-slate-800 flex items-center gap-3">
        <div className="h-9 w-9 rounded-lg bg-blue-600 flex items-center justify-center shrink-0">
          <FlaskConical className="h-5 w-5 text-white" />
        </div>
        <div>
          <div className="text-base font-semibold tracking-tight text-white">ExperimentIQ</div>
          <div className="text-xs text-slate-400">Causal &amp; A/B Analytics</div>
        </div>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-x-auto lg:overflow-y-auto flex lg:block gap-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = activeSection === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onNavigate(item.id)}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors whitespace-nowrap w-auto lg:w-full text-left ${
                isActive
                  ? "bg-slate-800 text-white border border-slate-700"
                  : "text-slate-300 hover:bg-slate-800/60 hover:text-white"
              }`}
            >
              <Icon className={`h-4 w-4 shrink-0 ${isActive ? "text-blue-400" : "text-slate-400"}`} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="hidden lg:block px-5 py-4 border-t border-slate-800 text-xs text-slate-400">
        <div className="uppercase tracking-wider text-[10px] font-semibold text-slate-500 mb-1">
          Active Experiment
        </div>
        <div className="text-slate-200 font-medium truncate" title={experimentName}>
          {experimentName}
        </div>
        <div className="mt-1 text-slate-500">Hillstrom 2008 Dataset</div>
      </div>
    </aside>
  );
}
