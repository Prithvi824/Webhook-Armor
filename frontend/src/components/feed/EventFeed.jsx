import { useStore } from '../../stores/useStore';
import EventRow from './EventRow';
import EmptyState from '../common/EmptyState';

const COLS = ['Time', 'Event ID', 'Scenario', 'Signature', 'Status', 'Duration', 'Reason'];

export default function EventFeed() {
  const events = useStore(s => s.events);
  return (
    <div className="flex-1 min-h-0 flex flex-col border border-[#21262d] rounded-lg bg-[#161b22] overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2 border-b border-[#21262d] shrink-0">
        <h2 className="text-xs font-mono text-[#7d8590] uppercase tracking-widest">Live Event Feed</h2>
        <span className="text-xs font-mono text-[#7d8590]">{events.length} / 200</span>
      </div>
      <div className="overflow-auto flex-1">
        {events.length === 0 ? (
          <EmptyState message="No events yet — trigger a scenario to begin." />
        ) : (
          <table className="w-full text-sm min-w-[700px]">
            <thead className="sticky top-0 bg-[#161b22] border-b border-[#21262d] z-10">
              <tr>
                {COLS.map(c => (
                  <th key={c} className="px-3 py-2 text-left text-xs font-medium text-[#7d8590] whitespace-nowrap">
                    {c}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {events.map(e => <EventRow key={e._rowKey ?? e.event_id} event={e} />)}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
