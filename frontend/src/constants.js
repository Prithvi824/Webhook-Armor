export const STATUS_COLORS = {
  QUEUED:        'text-sky-400    border-sky-400/30    bg-sky-400/10',
  PROCESSING:    'text-amber-400  border-amber-400/30  bg-amber-400/10',
  COMPLETED:     'text-green-400  border-green-400/30  bg-green-400/10',
  RETRYING:      'text-amber-400  border-amber-400/30  bg-amber-400/10',
  FAILED:        'text-rose-400   border-rose-400/30   bg-rose-400/10',
  DEAD_LETTERED: 'text-violet-400 border-violet-400/30 bg-violet-400/10',
  DUPLICATE:     'text-orange-400 border-orange-400/30 bg-orange-400/10',
};

export const SCENARIO_CONFIG = [
  {
    id: 'duplicate',
    label: 'Duplicate Delivery',
    icon: 'Copy',
    color: 'text-orange-400',
    description: 'Fires same event_id twice. Redis SET NX blocks the second atomically.',
  },
  {
    id: 'dead_letter',
    label: 'Dead Letter',
    icon: 'Skull',
    color: 'text-violet-400',
    description: 'Sends simulate_failure=true. Worker retries 3× with exponential backoff then dead-letters.',
  },
  {
    id: 'signature_attack',
    label: 'Signature Attack',
    icon: 'ShieldOff',
    color: 'text-rose-400',
    description: 'Sends with invalid HMAC. Rejected at the door — never enters the queue.',
  },
  {
    id: 'campaign_blast',
    label: 'Campaign Blast',
    icon: 'Zap',
    color: 'text-sky-400',
    description: 'Fires 50 concurrent events. Queue absorbs burst; nothing dropped.',
  },
];

export const STATUS_HEX = {
  QUEUED:        '#38bdf8',
  PROCESSING:    '#fbbf24',
  COMPLETED:     '#4ade80',
  RETRYING:      '#fbbf24',
  FAILED:        '#fb7185',
  DEAD_LETTERED: '#a78bfa',
  DUPLICATE:     '#fb923c',
};
