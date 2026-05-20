import { RotateCcw, Loader2 } from 'lucide-react';
import { useReplayOneMutation } from '../../hooks/mutations/useReplayMutation';
import { useStore } from '../../stores/useStore';

function truncId(id = '') {
  return id.length > 22 ? `${id.slice(0, 9)}…${id.slice(-6)}` : id;
}

export default function DeadLetterRow({ item }) {
  const replayOne = useReplayOneMutation();
  const addOrUpdateEvent = useStore(s => s.addOrUpdateEvent);

  function handleReplay() {
    replayOne.mutate(item.event_id, {
      onSuccess: () => addOrUpdateEvent({ event_id: item.event_id, status: 'QUEUED' }),
    });
  }

  return (
    <tr className="border-b border-[#21262d] hover:bg-[#1c2128] transition-colors">
      <td className="px-3 py-2 font-mono text-xs text-violet-400 whitespace-nowrap" title={item.event_id}>
        {truncId(item.event_id)}
      </td>
      <td className="px-3 py-2 font-mono text-xs text-[#7d8590] whitespace-nowrap">
        {item.retry_count ?? 3}
      </td>
      <td className="px-3 py-2 text-xs text-rose-400 max-w-[240px] truncate" title={item.failure_reason}>
        {item.failure_reason}
      </td>
      <td className="px-3 py-2 whitespace-nowrap">
        <button
          onClick={handleReplay}
          disabled={replayOne.isPending}
          className="flex items-center gap-1 text-xs font-mono text-sky-400 hover:text-sky-300 disabled:opacity-50 transition-colors"
        >
          {replayOne.isPending ? <Loader2 size={12} className="animate-spin" /> : <RotateCcw size={12} />}
          Replay
        </button>
      </td>
    </tr>
  );
}
