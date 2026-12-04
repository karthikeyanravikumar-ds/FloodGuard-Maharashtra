const BASE = '/api';

async function fetchJson(url, options = {}) {
  const res = await fetch(`${BASE}${url}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.error || `Request failed: ${res.status}`);
  }
  return data;
}

export const api = {
  getI18n: () => fetchJson('/i18n'),
  getVillages: (district = 'All Districts', priority = 'All Priorities') => {
    const params = new URLSearchParams({ district, priority });
    return fetchJson(`/villages?${params.toString()}`);
  },
  getVillageDetail: (village, district, radiusKm = 5.0) => {
    const params = new URLSearchParams({ radius_km: String(radiusKm) });
    if (district && district !== 'All Districts') params.set('district', district);
    return fetchJson(`/village/${encodeURIComponent(village)}?${params.toString()}`);
  },
  getFacilities: (village, district) => {
    const params = new URLSearchParams();
    if (village) params.set('village', village);
    if (district && district !== 'All Districts') params.set('district', district);
    return fetchJson(`/facilities?${params.toString()}`);
  },
  getGisLayer: (layer) => fetchJson(`/gis/${layer}`),
  getDirectives: (payload) =>
    fetchJson('/directives', { method: 'POST', body: JSON.stringify(payload) }),
  calculateRoute: (payload) =>
    fetchJson('/route', { method: 'POST', body: JSON.stringify(payload) }),
  getLiveTelemetry: (district, lat = 20.1, lon = 79.3) =>
    fetchJson(`/live/${encodeURIComponent(district)}?lat=${lat}&lon=${lon}`),
  getSystemAudit: () => fetchJson('/system/audit'),
  getSosContacts: (village, district) => {
    const params = new URLSearchParams();
    if (district && district !== 'All Districts') params.set('district', district);
    return fetchJson(`/sos/contacts/${encodeURIComponent(village)}?${params.toString()}`);
  },
  dispatchSos: (payload) =>
    fetchJson('/sos', { method: 'POST', body: JSON.stringify(payload) }),
};
