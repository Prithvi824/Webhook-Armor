import { useMutation } from '@tanstack/react-query';
import { triggerScenario } from '../../services/api';

export function useScenarioMutation() {
  return useMutation({
    mutationFn: (scenario) => triggerScenario(scenario),
  });
}
