import { useQuery } from '@tanstack/react-query';
import { fetchMetricsSummary } from '../../services/api';

export function useMetricsSummaryQuery() {
  return useQuery({
    queryKey: ['metrics-summary'],
    queryFn: fetchMetricsSummary,
    refetchInterval: 2000,
    staleTime: 1000,
    placeholderData: { received: 0, processed: 0, retried: 0, dead_lettered: 0, failed: 0 },
  });
}
