import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { useStore } from '../../stores/useStore';

function fmtTime(ts) {
  return new Date(ts).toLocaleTimeString('en-US', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-[#161b22] border border-[#21262d] rounded px-3 py-2 text-xs font-mono">
      <p className="text-[#7d8590] mb-1">{fmtTime(label)}</p>
      {payload.map(p => (
        <p key={p.dataKey} style={{ color: p.stroke }}>{p.dataKey}: {p.value}</p>
      ))}
    </div>
  );
}

export default function ThroughputChart() {
  const chartData = useStore(s => s.chartData);

  return (
    <div className="border border-[#21262d] rounded-lg bg-[#161b22] px-4 pt-3 pb-2 shrink-0" style={{ height: '140px' }}>
      <h2 className="text-xs font-mono text-[#7d8590] uppercase tracking-widest mb-2">
        Throughput — 5 s buckets
      </h2>
      {chartData.length < 2 ? (
        <p className="text-xs text-[#7d8590] font-mono text-center pt-2">Waiting for events…</p>
      ) : (
        <ResponsiveContainer width="100%" height={80}>
          <LineChart data={chartData} margin={{ top: 0, right: 4, bottom: 0, left: -28 }}>
            <XAxis dataKey="time" tickFormatter={fmtTime} tick={{ fill: '#7d8590', fontSize: 9 }} interval="preserveStartEnd" />
            <YAxis tick={{ fill: '#7d8590', fontSize: 9 }} allowDecimals={false} />
            <Tooltip content={<CustomTooltip />} />
            <Line type="monotone" dataKey="received"  stroke="#38bdf8" strokeWidth={1.5} dot={false} name="received" />
            <Line type="monotone" dataKey="completed" stroke="#4ade80" strokeWidth={1.5} dot={false} name="completed" />
            <Line type="monotone" dataKey="failed"    stroke="#fb7185" strokeWidth={1.5} dot={false} name="failed" />
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
