import { clsx } from 'clsx';
import { STATUS_COLORS } from '../../constants';

export default function StatusBadge({ status }) {
  return (
    <span className={clsx(
      'inline-flex items-center px-2 py-0.5 rounded border text-xs font-mono whitespace-nowrap',
      STATUS_COLORS[status] ?? 'text-[#7d8590] border-[#21262d]'
    )}>
      {status}
    </span>
  );
}
