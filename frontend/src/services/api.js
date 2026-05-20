import http from './axiosInstance';

export async function triggerScenario(scenario) {
  const { data } = await http.post(`/scenarios/start-scenario?scenario=${scenario}`);
  return data;
}

export async function fetchEvents(limit = 100) {
  const { data } = await http.get(`/events?limit=${limit}`);
  return data;
}

export async function fetchDeadLetters() {
  const { data } = await http.get('/events/dead-letters');
  return data;
}

export async function fetchMetricsSummary() {
  const { data } = await http.get('/metrics/summary');
  return data;
}

export async function replayOne(eventId) {
  const { data } = await http.post(`/replay/${eventId}`);
  return data;
}

export async function replayAll() {
  const { data } = await http.post('/replay');
  return data;
}
