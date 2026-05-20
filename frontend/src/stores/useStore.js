import { create } from 'zustand';

const MAX_EVENTS = 200;

export const useStore = create((set) => ({
  // Event feed — newest first, max 200, WS-driven
  events: [],
  addOrUpdateEvent(update) {
    set(state => {
      // DUPLICATE is a separate delivery attempt, not a status update of the
      // original event. Give it its own row so COMPLETED isn't overwritten.
      if (update.status === 'DUPLICATE') {
        const entry = { ...update, _rowKey: `${update.event_id}_dup_${Date.now()}`, _ts: Date.now() };
        return { events: [entry, ...state.events].slice(0, MAX_EVENTS) };
      }
      // For all other statuses, upsert the canonical event row (skip dup rows).
      const idx = state.events.findIndex(e => e.event_id === update.event_id && e.status !== 'DUPLICATE');
      if (idx !== -1) {
        const updated = [...state.events];
        updated[idx] = { ...updated[idx], ...update };
        return { events: updated };
      }
      return { events: [{ ...update, _rowKey: update.event_id, _ts: Date.now() }, ...state.events].slice(0, MAX_EVENTS) };
    });
  },

  // Throughput chart — 5-second buckets, last 24 points (2 min), WS-driven.
  // Merges into the current bucket instead of appending a duplicate timestamp.
  chartData: [],
  appendChartPoint(point) {
    set(state => {
      const data = state.chartData;
      const last = data[data.length - 1];
      if (last && last.time === point.time) {
        return {
          chartData: [...data.slice(0, -1), {
            time: point.time,
            received:  last.received  + point.received,
            completed: last.completed + point.completed,
            failed:    last.failed    + point.failed,
          }],
        };
      }
      return { chartData: [...data, point].slice(-24) };
    });
  },

  // WebSocket connection status
  wsStatus: 'disconnected',
  setWsStatus(s) { set({ wsStatus: s }); },
}));
