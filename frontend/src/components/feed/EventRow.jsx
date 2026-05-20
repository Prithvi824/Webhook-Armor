import StatusBadge from './StatusBadge';

function fmtTime(iso) {
  const d = iso ? new Date(iso) : new Date();
  return d.toLocaleTimeString('en-US', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

function truncId(id = '') {
  return id.length > 22 ? `${id.slice(0, 9)}…${id.slice(-6)}` : id;
}

export default function EventRow({ event }) {
  return (
    <tr className="border-b border-[#21262d] hover:bg-[#1c2128] transition-colors">
      <td className="px-3 py-2 font-mono text-xs text-[#7d8590] whitespace-nowrap">
        {fmtTime(event.created_at)}
      </td>
      <td className="px-3 py-2 font-mono text-xs text-sky-400 whitespace-nowrap" title={event.event_id}>
        {truncId(event.event_id)}
      </td>
      <td className="px-3 py-2 text-xs text-[#7d8590] whitespace-nowrap">
        {event.scenario_type ?? '—'}
      </td>
      <td className="px-3 py-2 text-xs whitespace-nowrap">
        {event.signature_valid === true  && <span className="font-mono text-green-400">✓ valid</span>}
        {event.signature_valid === false && <span className="font-mono text-rose-400">✗ invalid</span>}
        {event.signature_valid == null   && <span className="text-[#7d8590]">—</span>}
      </td>
      <td className="px-3 py-2 whitespace-nowrap">
        <StatusBadge status={event.status} />
      </td>
      <td className="px-3 py-2 font-mono text-xs text-[#7d8590] whitespace-nowrap">
        {event.processing_time_ms != null ? `${event.processing_time_ms} ms` : '—'}
      </td>
      <td className="px-3 py-2 text-xs text-rose-400 max-w-[200px] truncate" title={event.failure_reason ?? ''}>
        {event.failure_reason ?? ''}
      </td>
    </tr>
  );
}
