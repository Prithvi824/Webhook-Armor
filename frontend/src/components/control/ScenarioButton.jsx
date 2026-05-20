import { Loader2, Copy, Skull, ShieldOff, Zap } from 'lucide-react';
import { useScenarioMutation } from '../../hooks/mutations/useScenarioMutation';

const ICONS = { Copy, Skull, ShieldOff, Zap };

export default function ScenarioButton({ scenario }) {
  const mutation = useScenarioMutation();
  const Icon = ICONS[scenario.icon] ?? Zap;

  return (
    <button
      onClick={() => mutation.mutate(scenario.id)}
      disabled={mutation.isPending}
      className="w-full text-left p-4 rounded-lg border border-[#21262d] bg-[#161b22] hover:border-[#30363d] hover:bg-[#1c2128] transition-all disabled:opacity-60"
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Icon size={14} className={scenario.color} />
          <span className="text-sm font-medium text-[#e6edf3]">{scenario.label}</span>
        </div>
        {mutation.isPending && <Loader2 size={13} className="animate-spin text-sky-400 shrink-0" />}
      </div>
      <p className="mt-1.5 text-xs text-[#7d8590] leading-relaxed">{scenario.description}</p>
      {mutation.isSuccess && (
        <p className="mt-2 text-xs font-mono text-green-400">
          ↑ {mutation.data?.events_fired ?? 1} event{(mutation.data?.events_fired ?? 1) !== 1 ? 's' : ''} fired
        </p>
      )}
      {mutation.isError && (
        <p className="mt-2 text-xs font-mono text-rose-400">Failed — is the backend running?</p>
      )}
    </button>
  );
}
