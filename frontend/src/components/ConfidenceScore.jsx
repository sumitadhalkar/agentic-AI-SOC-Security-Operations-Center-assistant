// File: src/components/ConfidenceScore.jsx
// Purpose: Renders an agent's model confidence score as a small progress
// bar, part of the platform's Explainability requirement.

export default function ConfidenceScore({ value }) {
  const percent = Math.round((Number(value) || 0) * 100);
  const barColor = percent >= 70 ? "bg-emerald-500" : percent >= 40 ? "bg-yellow-500" : "bg-red-500";

  return (
    <div className="flex items-center gap-2 w-full max-w-[160px]">
      <div className="flex-1 h-1.5 rounded bg-soc-border overflow-hidden">
        <div className={`h-full ${barColor}`} style={{ width: `${percent}%` }} />
      </div>
      <span className="text-xs text-slate-400 w-9 text-right">{percent}%</span>
    </div>
  );
}
