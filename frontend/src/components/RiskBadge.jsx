// File: src/components/RiskBadge.jsx
// Purpose: Consistent color-coded risk score chip used across the Alert
// Queue, Incident Detail, and Dashboard pages.

export default function RiskBadge({ score }) {
  const value = Number(score) || 0;
  let colorClasses = "bg-emerald-900/50 text-emerald-300 border-emerald-700";
  if (value >= 80) colorClasses = "bg-red-900/50 text-red-300 border-red-700";
  else if (value >= 55) colorClasses = "bg-orange-900/50 text-orange-300 border-orange-700";
  else if (value >= 30) colorClasses = "bg-yellow-900/50 text-yellow-300 border-yellow-700";

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded border text-xs font-semibold ${colorClasses}`}>
      Risk {value.toFixed(0)}
    </span>
  );
}
