import React, { useEffect, useState } from 'react';
import { Navigation } from 'lucide-react';
import { api } from '../api';
import { cleanText } from '../utils/text';
import GisMap from './GisMap';

export default function RouteSimulator({
  village,
  district,
  detail,
  facilities,
  preselectedFacility,
  setPreselectedFacility,
  onSelectVillage,
  t,
  buttonLabel,
}) {
  const [adminOffices, setAdminOffices] = useState([]);
  const [destKey, setDestKey] = useState('');
  const [routeResult, setRouteResult] = useState(null);
  const [routeLoading, setRouteLoading] = useState(false);
  const [routeError, setRouteError] = useState('');

  // Load Major Administration Offices once
  useEffect(() => {
    api.getGisLayer('admin_offices')
      .then((geo) => {
        const list = (geo?.features || []).map((f) => ({
          key: `ADM:${f.properties.name}`,
          name: f.properties.name,
          category: f.properties.category || 'Administration Office',
          district: f.properties.district || '',
          lat: f.geometry?.coordinates?.[1],
          lon: f.geometry?.coordinates?.[0],
        }));
        setAdminOffices(list);
      })
      .catch(() => {});
  }, []);

  // Clear stale route whenever the selected village or district changes
  useEffect(() => {
    setRouteResult(null);
    setRouteError('');
  }, [village, district]);

  // Reset destination to nearest facility on village change, or apply explicit preselection
  useEffect(() => {
    if (preselectedFacility) {
      const key = `FAC:${preselectedFacility}`;
      setDestKey(key);
      setPreselectedFacility('');
      handleFindRoute(key);
    } else if (facilities.length) {
      setDestKey(`FAC:${facilities[0].facility_name}`);
    }
  }, [village, facilities, preselectedFacility]);

  const handleFindRoute = async (overrideKey) => {
    const key = overrideKey || destKey;
    if (!key || !village) return;
    setRouteLoading(true);
    setRouteError('');
    try {
      const payload = { origin_village: village, origin_district: district };
      if (key.startsWith('ADM:')) {
        const name = key.slice(4);
        const office = adminOffices.find((o) => o.name === name);
        if (!office) throw new Error('Administration office coordinates not found');
        payload.dest_lat = office.lat;
        payload.dest_lon = office.lon;
      } else {
        payload.dest_facility = key.startsWith('FAC:') ? key.slice(4) : key;
      }
      const res = await api.calculateRoute(payload);
      setRouteResult(res.route);
    } catch (e) {
      setRouteResult(null);
      setRouteError(e.message);
    } finally {
      setRouteLoading(false);
    }
  };

  return (
    <div>
      <div className="card" style={{ marginBottom: '16px', display: 'flex', gap: '12px', alignItems: 'end', flexWrap: 'wrap' }}>
        <div style={{ flex: 1, minWidth: '260px' }}>
          <label style={{ fontSize: '12.5px', fontWeight: 600, display: 'block', marginBottom: '6px' }}>
            {t('dest_facility_label')} (Hospital / Administration Office)
          </label>
          <select
            value={destKey}
            onChange={(e) => setDestKey(e.target.value)}
            style={{ width: '100%', padding: '9px 10px', borderRadius: '8px', border: '1px solid #cbd5e1', fontFamily: 'inherit' }}
          >
            <optgroup label="Emergency Hospitals">
              {facilities.map((f) => (
                <option key={`FAC:${f.facility_name}`} value={`FAC:${f.facility_name}`}>
                  {f.facility_name} ({Number(f.user_distance_km || 0).toFixed(1)} km)
                </option>
              ))}
            </optgroup>
            <optgroup label="Major Administration Offices & Relief Hubs">
              {adminOffices.map((o) => (
                <option key={o.key} value={o.key}>
                  {o.name} ({o.district})
                </option>
              ))}
            </optgroup>
          </select>
        </div>
        <button className="btn btn-primary" onClick={() => handleFindRoute()} disabled={routeLoading}>
          <Navigation size={14} /> {routeLoading ? t('calculating_route_spinner') : cleanText(buttonLabel || t('qa_route_btn'))}
        </button>
      </div>

      {routeError && <div className="alert-box alert-danger">{routeError}</div>}

      {routeResult ? (
        <div className="card" style={{ marginBottom: '16px' }}>
          <div className={`alert-box ${routeResult.flood_exposure_km > 0 ? 'alert-warn' : 'alert-success'}`}>
            {routeResult.flood_exposure_km > 0
              ? `Caution: ${routeResult.flood_exposure_km} km of this corridor passes near mapped flood inundation zones (highlighted in blue on the map).`
              : 'Clear Corridor: 0.0 km overlap with mapped flood inundation zones (blue flood zones shown on map for reference).'}
          </div>
          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-title">Distance</div>
              <div className="kpi-value">{routeResult.route_distance_km} km</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-title">Travel Time</div>
              <div className="kpi-value">{routeResult.estimated_time_minutes} min</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-title">Route Risk</div>
              <div className="kpi-value">{routeResult.route_risk}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-title">Flood Inundation</div>
              <div className="kpi-value">{routeResult.flood_exposure_km} km</div>
            </div>
          </div>
          <GisMap
            selectedDistrict={district}
            selectedVillage={village}
            centroid={detail?.centroid}
            bounds={detail?.bounds}
            activeRoute={routeResult}
            showRoads={true}
            height={440}
            onSelectVillage={onSelectVillage}
            t={t}
          />
        </div>
      ) : (
        <div className="card">
          <GisMap
            selectedDistrict={district}
            selectedVillage={village}
            centroid={detail?.centroid}
            bounds={detail?.bounds}
            showRoads={true}
            height={420}
            onSelectVillage={onSelectVillage}
            t={t}
          />
        </div>
      )}
    </div>
  );
}
