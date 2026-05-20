# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
npm run dev      # dev server at localhost:5173
npm run build    # production build to dist/
npm run preview  # serve the built dist/ locally
```

## Tech Stack

React 18 · Vite 5 · Tailwind CSS 3 · Zustand 5 · TanStack Query v5 · axios · sonner · recharts · lucide-react

## State Ownership — Critical Distinction

**Zustand** (`src/stores/useStore.js`) owns only real-time WebSocket state:
- `events[]` — live event feed, max 200, newest first
- `chartData[]` — 5-second throughput buckets, last 24 points
- `wsStatus` — `'connecting' | 'connected' | 'disconnected'`

**TanStack Query** owns all server-polled state:
- `['metrics-summary']` — polled every 2 s via `useMetricsSummaryQuery`
- `['dead-letters']` — fetched on mount and invalidated on replay or `DEAD_LETTERED` WS event

Never put metrics or dead letters into Zustand. Never poll manually with `setInterval`.

## Hook Architecture

```
useWebSocket          — WS connection, toasts, Zustand writes, TQ invalidation
hooks/queries/
  useMetricsSummaryQuery   — refetchInterval: 2000
  useDeadLettersQuery      — staleTime: 10000, select unwraps items[]
hooks/mutations/
  useScenarioMutation      — POST /scenarios/start-scenario
  useReplayOneMutation     — POST /replay/:id, invalidates ['dead-letters']
  useReplayAllMutation     — POST /replay, invalidates ['dead-letters']
```

## Service Layer

`src/services/axiosInstance.js` — creates an axios instance with `baseURL: VITE_API_BASE_URL`.
`src/services/api.js` — thin wrappers that return `data` from axios responses. All components import from here, never from axiosInstance directly.

## Environment Variables

| Variable | Dev default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | axios baseURL |
| `VITE_WS_URL` | `ws://localhost:8000/ws` | WebSocket URL |

CORS is handled by the FastAPI backend — no Vite proxy is used. Override in `.env.local` (git-ignored).

## Key Patterns

**useWebSocket** uses `useStore(s => s.action)` selectors (not `useStore()`) so it never triggers re-renders. It assigns to `connectRef.current` on every render so reconnect timeouts always call the latest closure.

**appendChartPoint** merges into the current bucket if the timestamp matches, preventing duplicate x-axis values in the chart.

**Toasts** fire for every WS message via sonner. Color comes from `STATUS_HEX` in `constants.js` (hex values, required for sonner's `style` prop — Tailwind class names don't work there).

**TanStack Query v5 API note**: `placeholderData` replaces v4's `keepPreviousData`. `isPending` replaces `isLoading` for mutations.
