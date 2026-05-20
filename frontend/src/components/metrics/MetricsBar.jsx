import { ArrowDownToLine, CheckCircle2, RefreshCw, Skull, AlertTriangle } from 'lucide-react';
import { useMetricsSummaryQuery } from '../../hooks/queries/useMetricsSummaryQuery';
import MetricCard from './MetricCard';

export default function MetricsBar() {
  const { data: m } = useMetricsSummaryQuery();
  const cards = [
    { label: 'Received',      value: m.received,      accentClass: 'border-l-sky-400',    icon: ArrowDownToLine },
    { label: 'Processed',     value: m.processed,     accentClass: 'border-l-green-400',  icon: CheckCircle2 },
    { label: 'Retried',       value: m.retried,       accentClass: 'border-l-amber-400',  icon: RefreshCw },
    { label: 'Dead Lettered', value: m.dead_lettered, accentClass: 'border-l-violet-400', icon: Skull },
    { label: 'Failed',        value: m.failed,        accentClass: 'border-l-rose-400',   icon: AlertTriangle },
  ];
  return (
    <div className="flex gap-3 shrink-0">
      {cards.map(c => <MetricCard key={c.label} {...c} />)}
    </div>
  );
}
