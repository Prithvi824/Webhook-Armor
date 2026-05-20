import { useState } from 'react';
import { ChevronDown, ChevronRight, Loader2, RotateCcw } from 'lucide-react';
import { useDeadLettersQuery } from '../../hooks/queries/useDeadLettersQuery';
import { useReplayAllMutation } from '../../hooks/mutations/useReplayMutation';
import DeadLetterRow from './DeadLetterRow';
import EmptyState from '../common/EmptyState';

export default function DeadLetterPanel() {
  const [open, setOpen] = useState(true);
  const { data: deadLetters = [] } = useDeadLettersQuery();
  const replayAll = useReplayAllMutation();

  return (
    <div className="border border-[#21262d] rounded-lg bg-[#161b22] shrink-0">
      <div className="flex items-center justify-between px-4 py-2 border-b border-[#21262d]">
        <button
          onClick={() => setOpen(o => !o)}
          className="flex items-center gap-2 text-xs font-mono text-[#7d8590] uppercase tracking-widest hover:text-[#e6edf3] transition-colors"
        >
          {open ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
          Dead Letter Queue
          {deadLetters.length > 0 && (
            <span className="ml-1 px-1.5 py-0.5 rounded-full bg-violet-400/20 text-violet-400 text-[10px] font-mono">
              {deadLetters.length}
            </span>
          )}
        </button>
        {open && deadLetters.length > 0 && (
          <button
            onClick={() => replayAll.mutate()}
            disabled={replayAll.isPending}
            className="flex items-center gap-1 text-xs font-mono text-sky-400 hover:text-sky-300 disabled:opacity-50 transition-colors"
          >
            {replayAll.isPending ? <Loader2 size={12} className="animate-spin" /> : <RotateCcw size={12} />}
            Replay All
          </button>
        )}
      </div>
      {open && (
        deadLetters.length === 0 ? (
          <EmptyState message="No dead-lettered events." compact />
        ) : (
          <div className="overflow-auto max-h-48">
            <table className="w-full text-sm min-w-[500px]">
              <thead className="sticky top-0 bg-[#161b22] border-b border-[#21262d]">
                <tr>
                  {['Event ID', 'Retries', 'Failure Reason', 'Action'].map(h => (
                    <th key={h} className="px-3 py-2 text-left text-xs font-medium text-[#7d8590] whitespace-nowrap">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {deadLetters.map(item => <DeadLetterRow key={item.event_id} item={item} />)}
              </tbody>
            </table>
          </div>
        )
      )}
    </div>
  );
}
