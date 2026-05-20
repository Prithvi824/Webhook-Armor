import { useEffect, useRef } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { useStore } from '../stores/useStore';
import { STATUS_HEX } from '../constants';

const RECONNECT_DELAYS = [1000, 2000, 4000, 8000, 16000, 30000];

function buildWsUrl() {
  if (import.meta.env.VITE_WS_URL) return import.meta.env.VITE_WS_URL;
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}/ws`;
}

function truncId(id = '') {
  return id.length > 13 ? `${id.slice(0, 8)}…` : id;
}

export function useWebSocket() {
  // Selective subscriptions — Zustand actions are stable so these never trigger re-renders
  const addOrUpdateEvent = useStore(s => s.addOrUpdateEvent);
  const appendChartPoint = useStore(s => s.appendChartPoint);
  const setWsStatus      = useStore(s => s.setWsStatus);
  const queryClient = useQueryClient();

  const wsRef       = useRef(null);
  const attemptRef  = useRef(0);
  const unmountedRef = useRef(false);
  // Always hold the latest connect so setTimeout reconnects pick up fresh refs
  const connectRef  = useRef(null);

  connectRef.current = function connect() {
    if (unmountedRef.current) return;
    setWsStatus('connecting');

    const ws = new WebSocket(buildWsUrl());
    wsRef.current = ws;

    ws.onopen = () => {
      setWsStatus('connected');
      attemptRef.current = 0;
    };

    ws.onmessage = (e) => {
      let batch;
      try { batch = JSON.parse(e.data); } catch { return; }
      if (!Array.isArray(batch)) batch = [batch];

      batch.forEach(msg => {
        addOrUpdateEvent(msg);

        if (msg.status === 'DEAD_LETTERED') {
          queryClient.invalidateQueries({ queryKey: ['dead-letters'] });
        }

        const label = msg.scenario_type
          ? `${msg.scenario_type} · ${truncId(msg.event_id)}`
          : truncId(msg.event_id);
        toast(`Event ${label} → ${msg.status}`, {
          style: {
            borderLeftColor: STATUS_HEX[msg.status] ?? '#7d8590',
            borderLeftWidth: '3px',
          },
        });
      });

      const now = Date.now();
      const bucket = Math.floor(now / 5000) * 5000;
      const received  = batch.filter(m => m.status === 'QUEUED').length;
      const completed = batch.filter(m => m.status === 'COMPLETED').length;
      const failed    = batch.filter(m => ['FAILED', 'DEAD_LETTERED', 'DUPLICATE'].includes(m.status)).length;
      if (received + completed + failed > 0) {
        appendChartPoint({ time: bucket, received, completed, failed });
      }
    };

    ws.onclose = () => {
      if (unmountedRef.current) return;
      setWsStatus('disconnected');
      const delay = RECONNECT_DELAYS[Math.min(attemptRef.current, RECONNECT_DELAYS.length - 1)];
      attemptRef.current += 1;
      setTimeout(() => connectRef.current(), delay);
    };

    ws.onerror = () => ws.close();
  };

  useEffect(() => {
    unmountedRef.current = false;
    connectRef.current();
    return () => {
      unmountedRef.current = true;
      wsRef.current?.close();
    };
  }, []);
}
