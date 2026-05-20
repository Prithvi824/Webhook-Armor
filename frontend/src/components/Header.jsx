import { Webhook } from 'lucide-react';
import { useStore } from '../stores/useStore';

const WS_STYLES = {
  connected:    'bg-green-400 shadow-[0_0_8px_rgba(74,222,128,0.8)]',
  connecting:   'bg-amber-400 animate-pulse',
  disconnected: 'bg-rose-400',
};

export default function Header() {
  const wsStatus = useStore(s => s.wsStatus);
  return (
    <header className="shrink-0 border-b border-[#21262d] bg-[#161b22] px-6 py-3 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <Webhook className="text-sky-400" size={20} />
        <span className="font-semibold text-[#e6edf3] tracking-tight">Webhook Reliability Simulator</span>
        <span className="text-xs text-[#7d8590] font-mono">v1.0</span>
      </div>
      <div className="flex items-center gap-2">
        <div className={`w-2 h-2 rounded-full transition-all ${WS_STYLES[wsStatus]}`} />
        <span className="text-xs font-mono text-[#7d8590]">{wsStatus}</span>
      </div>
    </header>
  );
}
