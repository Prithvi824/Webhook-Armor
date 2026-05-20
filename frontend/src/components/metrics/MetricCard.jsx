export default function MetricCard({ label, value, accentClass, icon: Icon }) {
  return (
    <div className={`flex-1 min-w-0 p-3 rounded-lg border border-[#21262d] bg-[#161b22] border-l-2 ${accentClass}`}>
      <div className="flex items-center justify-between mb-1">
        <span className="text-xs text-[#7d8590] truncate">{label}</span>
        {Icon && <Icon size={13} className="text-[#7d8590] shrink-0" />}
      </div>
      <p className="text-2xl font-mono font-semibold text-[#e6edf3] tabular-nums">{value}</p>
    </div>
  );
}
