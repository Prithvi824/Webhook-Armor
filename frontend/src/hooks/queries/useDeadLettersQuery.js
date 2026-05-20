import { useQuery } from '@tanstack/react-query';
import { fetchDeadLetters } from '../../services/api';

export function useDeadLettersQuery() {
  return useQuery({
    queryKey: ['dead-letters'],
    queryFn: fetchDeadLetters,
    staleTime: 10000,
    select: (data) => data.items ?? [],
  });
}
