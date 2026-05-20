# Webhook Event Processing System — Frontend

A real-time dashboard for monitoring distributed webhook processing. Events flow in live over WebSocket and the UI updates without any manual refresh.

Built with React 19, Vite, TanStack Query, Zustand, and Recharts.

---

## What It Does

The dashboard gives you a live view into everything happening in the backend pipeline — new events arriving, retries, failures, and dead-lettered events that need attention. You can trigger simulation scenarios with one click and watch the system respond in real time.

- **Live event feed** — every event and every status change appears instantly via WebSocket
- **Metrics bar** — received, processed, retried, dead-lettered, and failed counts, polled every 2 seconds
- **Throughput chart** — 5-second bucketed view of the last 2 minutes of traffic
- **Dead letter queue panel** — lists failed events with one-click replay (individually or all at once)
- **Scenario controls** — trigger duplicate delivery, dead-letter, signature attack, and campaign blast scenarios
- **Toast notifications** — every WebSocket event fires a toast with a status-coloured left border

---

## Tech Stack

| Purpose | Technology |
|---|---|
| Framework | React 19 + Vite 8 |
| Server state | TanStack Query v5 |
| Real-time / UI state | Zustand v5 |
| HTTP client | axios |
| Charts | Recharts |
| Notifications | sonner |
| Icons | lucide-react |
| Styling | Tailwind CSS 3 |

---

## State Management

The app makes a deliberate split between two kinds of state:

**Zustand** owns anything driven by the WebSocket — the live event feed, the throughput chart data, and the connection status. This state changes constantly and has no server source of truth to refetch from.

**TanStack Query** owns anything that comes from a REST endpoint — metrics (polled every 2s) and dead letters (fetched on mount and invalidated automatically after a replay). This means no manual `setInterval`, no hand-rolled loading states, and no cache synchronisation code.

```
WebSocket messages → Zustand (events, chartData, wsStatus)
GET /metrics/summary (every 2s) → TanStack Query ['metrics-summary']
GET /events/dead-letters → TanStack Query ['dead-letters']
POST /replay/:id → mutation → invalidates ['dead-letters']
```

---

## Key Design Decisions

**WebSocket reconnection** — the hook reconnects automatically with exponential backoff (1s → 2s → 4s → up to 30s). A `connectRef` pattern ensures that reconnect timeouts always call the latest closure rather than a stale one captured at mount time.

**Duplicate events as separate rows** — when the duplicate delivery scenario fires, both the original event (which completes successfully) and the rejected duplicate share the same `event_id`. Rather than merging them into one row (which causes one status to overwrite the other), duplicate-status messages are always inserted as their own row so you can see both delivery attempts independently.

**Chart bucket merging** — consecutive WebSocket messages that fall within the same 5-second window are merged into the existing bucket rather than appended. This prevents duplicate timestamps from breaking the x-axis in Recharts.

**TQ cache invalidation on DEAD_LETTERED** — when a WebSocket message arrives with `status: DEAD_LETTERED`, the hook calls `queryClient.invalidateQueries(['dead-letters'])`. The dead letter panel refetches automatically — no manual store update needed.

---

## Running Locally

**With Docker:**

```bash
docker compose up -d
```

Dashboard at `http://localhost:5173`. Requires the backend running at `http://localhost:8000`.

**Without Docker:**

```bash
npm install
npm run dev
```

---

## Environment Variables

The `.env` file is committed with development defaults:

```
VITE_API_BASE_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000/ws
```

Override in `.env.local` (git-ignored) without touching `.env`. For production builds, point these at your actual API domain before running `npm run build`.

---

## Project Structure

```
src/
├── components/
│   ├── chart/          # ThroughputChart (Recharts)
│   ├── control/        # ScenarioButton, ControlPanel
│   ├── dead-letter/    # DeadLetterPanel, DeadLetterRow
│   ├── feed/           # EventFeed, EventRow, StatusBadge
│   ├── metrics/        # MetricsBar, MetricCard
│   └── common/         # EmptyState, shared UI
├── hooks/
│   ├── queries/        # useMetricsSummaryQuery, useDeadLettersQuery
│   ├── mutations/      # useScenarioMutation, useReplayMutation
│   └── useWebSocket.js # WS connection, toasts, store writes, TQ invalidation
├── services/
│   ├── axiosInstance.js  # axios instance reading VITE_API_BASE_URL
│   └── api.js            # thin wrappers returning response data
├── stores/
│   └── useStore.js     # Zustand: events, chartData, wsStatus only
└── constants.js        # STATUS_COLORS, STATUS_HEX, scenario config
```
