import { useMutation, useQueryClient } from '@tanstack/react-query';
import { replayOne, replayAll } from '../../services/api';

export function useReplayOneMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (eventId) => replayOne(eventId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['dead-letters'] }),
  });
}

export function useReplayAllMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => replayAll(),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['dead-letters'] }),
  });
}
