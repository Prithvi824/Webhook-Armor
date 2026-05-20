import { SCENARIO_CONFIG } from '../../constants';
import ScenarioButton from './ScenarioButton';

export default function ControlPanel() {
  return (
    <div className="flex flex-col gap-3">
      <h2 className="text-xs font-mono text-[#7d8590] uppercase tracking-widest mb-1">Scenarios</h2>
      {SCENARIO_CONFIG.map(s => <ScenarioButton key={s.id} scenario={s} />)}
      <div className="mt-4 pt-4 border-t border-[#21262d]">
        <p className="text-xs text-[#7d8590] leading-relaxed">
          Each button fires real HTTP webhooks at{' '}
          <span className="font-mono text-sky-400/80">POST /webhook</span>.
          Watch the live feed respond.
        </p>
      </div>
    </div>
  );
}
