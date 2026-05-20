import { useEffect } from 'react';
import { Toaster } from 'sonner';
import { useWebSocket } from './hooks/useWebSocket';
import { useStore } from './stores/useStore';
import { fetchEvents } from './services/api';
import Header from './components/Header';
import ControlPanel from './components/control/ControlPanel';
import MetricsBar from './components/metrics/MetricsBar';
import EventFeed from './components/feed/EventFeed';
import DeadLetterPanel from './components/dead-letter/DeadLetterPanel';
import ThroughputChart from './components/chart/ThroughputChart';

export default function App() {
  useWebSocket();
  const addOrUpdateEvent = useStore(s => s.addOrUpdateEvent);

  useEffect(() => {
    fetchEvents(100)
      .then(data => data.items.forEach(e => addOrUpdateEvent(e)))
      .catch(() => {});
  }, [addOrUpdateEvent]);

  return (
    <div className="h-screen flex flex-col bg-[#0d1117] text-[#e6edf3] overflow-hidden">
      <Toaster
        position="bottom-right"
        theme="dark"
        visibleToasts={4}
        toastOptions={{
          duration: 2000,
          style: {
            background: '#161b22',
            border: '1px solid #21262d',
            color: '#e6edf3',
            fontFamily: '"JetBrains Mono", monospace',
            fontSize: '12px',
          },
        }}
      />
      <Header />
      <div className="flex flex-1 overflow-hidden">
        <aside className="w-80 shrink-0 border-r border-[#21262d] overflow-y-auto p-4">
          <ControlPanel />
        </aside>
        <main className="flex-1 flex flex-col overflow-hidden p-4 gap-4 min-w-0">
          <MetricsBar />
          <ThroughputChart />
          <EventFeed />
          <DeadLetterPanel />
        </main>
      </div>
    </div>
  );
}
