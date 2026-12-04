import React, { useEffect, useState } from 'react';
import { Navigation, Building2, AlertTriangle, CloudRain, Mountain, PhoneCall } from 'lucide-react';
import { api } from '../api';
import { cleanText } from '../utils/text';
import GisMap from '../components/GisMap';
import RouteSimulator from '../components/RouteSimulator';

export default function CitizenView({
  page,
  setPage,
  district,
  village,
  detail,
  facilities,
  t,
  onSelectVillage,
  preselectedFacility,
  setPreselectedFacility,
  onOpenSos,
}) {
  const [liveData, setLiveData] = useState(null);

  const record = detail?.record || {};
  const vuln = Number(record.vulnerability_score || 0);
  const flood = Number(record.flood_exposure_pct || 0);
  const hospDist = Number(record.hospital_dist_km || 0);
  const gisRisk = flood > 15 || vuln > 70 ? 'CRITICAL' : flood > 5 || vuln > 50 ? 'WARNING' : flood > 0 || vuln > 30 ? 'MODERATE' : 'LOW';
  const nearestHosp = facilities[0] || null;

  useEffect(() => {
    const targetDist = district === 'All Districts' ? (record.district || 'Gadchiroli') : district;
    const lat = record.latitude || detail?.centroid?.[0] || 20.1;
    const lon = record.longitude || detail?.centroid?.[1] || 79.3;
    api.getLiveTelemetry(targetDist, lat, lon)
      .then(setLiveData)
      .catch(() => {});
  }, [district, record.district, record.latitude, record.longitude, detail?.centroid]);

  if (page === 'FLOOD MAP') {
    return (
      <div className="fade-in">
        <div className="hero-card">
          <div>
            <h1>{cleanText(t('nav_flood_map'))} — {village || 'Maharashtra'}</h1>
            <p>Interactive flood zones, hospitals, and administration relief hubs across {record.district || district}</p>
          </div>
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <button className="btn btn-primary" onClick={() => setPage('ROUTE')}>
              <Navigation size={14} /> {cleanText(t('qa_route_btn'))}
            </button>
            <button className="btn btn-sos" onClick={onOpenSos}>
              <AlertTriangle size={14} /> SOS
            </button>
          </div>
        </div>
        <div
          className={`alert-box ${gisRisk === 'CRITICAL' ? 'alert-danger' : gisRisk === 'WARNING' ? 'alert-warn' : 'alert-info'}`}
          style={{ marginBottom: '14px' }}
        >
          <strong>{village} Summary:</strong> {flood.toFixed(2)}% mapped flood area | {t('vulnerability_score')} {vuln.toFixed(1)}/100 ({gisRisk}) | {t('nearest_healthcare')} {hospDist.toFixed(2)} km.
        </div>
        <div className="card">
          <GisMap
            selectedDistrict={district}
            selectedVillage={village}
            centroid={detail?.centroid}
            bounds={detail?.bounds}
            showRoads={false}
            height={560}
            onSelectVillage={onSelectVillage}
            t={t}
          />
        </div>
      </div>
    );
  }

  if (page === 'FACILITIES') {
    return (
      <div className="fade-in">
        <div className="hero-card">
          <div>
            <h1>{t('healthcare_fac_proximity_title', { village })}</h1>
            <p>{t('verified_med_infra')}</p>
          </div>
        </div>
        <div className="grid-3">
          {facilities.map((f, i) => (
            <div className="card card-interactive" key={f.facility_id || i}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                <span className="badge badge-info">{f.facility_type}</span>
                <strong style={{ color: '#1e3a5f' }}>{Number(f.user_distance_km || 0).toFixed(2)} km</strong>
              </div>
              <div style={{ fontWeight: 700, fontSize: '15px', marginBottom: '4px' }}>{f.facility_name}</div>
              <div style={{ fontSize: '12.5px', color: '#64748b', marginBottom: '12px' }}>{f.district}</div>
              <button
                className="btn btn-sm btn-primary"
                style={{ width: '100%' }}
                onClick={() => {
                  setPreselectedFacility(f.facility_name);
                  setPage('ROUTE');
                }}
              >
                <Navigation size={13} /> {cleanText(t('qa_route_btn'))}
              </button>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (page === 'ROUTE') {
    return (
      <div className="fade-in">
        <div className="hero-card">
          <div>
            <h1>{cleanText(t('nav_route'))} — {village}</h1>
            <p>Flood-aware evacuation to nearest Hospital or Major Administration / Relief Office ({record.district})</p>
          </div>
          <button className="btn btn-sos" onClick={onOpenSos}>
            <AlertTriangle size={14} /> SOS
          </button>
        </div>
        <RouteSimulator
          village={village}
          district={district}
          detail={detail}
          facilities={facilities}
          preselectedFacility={preselectedFacility}
          setPreselectedFacility={setPreselectedFacility}
          onSelectVillage={onSelectVillage}
          t={t}
        />
      </div>
    );
  }

  if (page === 'WEATHER') {
    const wPayload = liveData?.weather || {};
    const w = wPayload.weather || {};
    const rain1h = wPayload.rainfall?.last_1h_mm ?? 0;
    const imdStrong = liveData?.imd_strongest;
    const cwc = liveData?.cwc || {};
    return (
      <div className="fade-in">
        <div className="hero-card">
          <div>
            <h1>{cleanText(t('nav_weather'))} — {village}</h1>
            <p>{record.district} | {wPayload.source ? `Live Feed: ${wPayload.source}` : 'Connecting...'}</p>
          </div>
          <button className="btn btn-sos" onClick={onOpenSos}>
            <AlertTriangle size={14} /> SOS
          </button>
        </div>
        <div className="kpi-grid">
          <div className="kpi-card">
            <div className="kpi-title">{t('live_weather_title')}</div>
            <div className="kpi-value">{w.temperature_c != null ? `${Number(w.temperature_c).toFixed(1)}°C` : '--'}</div>
            <div className="kpi-sub">
              {w.description ? `${w.description} | Humidity ${w.humidity_pct ?? '--'}% | Wind ${w.wind_speed_ms ?? '--'} m/s` : 'Fetching live sensor'}
            </div>
          </div>
          <div className="kpi-card">
            <div className="kpi-title">Rainfall (1h)</div>
            <div className="kpi-value">{Number(rain1h).toFixed(1)} mm</div>
            <div className="kpi-sub">CWC Stations: {cwc.stations_count ?? 0}</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-title">{t('vulnerability_score')}</div>
            <div className="kpi-value">{vuln.toFixed(1)} / 100</div>
            <div className="kpi-sub">{t('inundation_footprint')}: {flood.toFixed(2)}%</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-title">{t('nearest_healthcare')}</div>
            <div className="kpi-value">{hospDist.toFixed(2)} km</div>
            <div className="kpi-sub">Verified medical unit</div>
          </div>
        </div>
        <div className="grid-2">
          <div className="card">
            <div style={{ fontWeight: 700, marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <CloudRain size={15} /> {t('official_bulletins_title')}
            </div>
            {imdStrong ? (
              <div className="alert-box alert-warn"><strong>IMD {imdStrong.severity}:</strong> {imdStrong.event}</div>
            ) : (
              <div className="alert-box alert-success">{t('no_active_imd_warning', { district: record.district || district })}</div>
            )}
          </div>
          <div className="card">
            <div style={{ fontWeight: 700, marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <PhoneCall size={15} /> {t('emergency_contacts_title')}
            </div>
            <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '13.5px', lineHeight: 1.8 }}>
              <li>National Emergency: <strong>112</strong></li>
              <li>District Disaster Control (DDMA): <strong>1077</strong></li>
              <li>Disaster Management / NDRF: <strong>1078 / 1070</strong></li>
              <li>Ambulance / Medical: <strong>108</strong></li>
            </ul>
          </div>
        </div>
      </div>
    );
  }

  // HOME
  const wHome = liveData?.weather?.weather || {};
  const wSource = liveData?.weather?.source;
  const imdStrong = liveData?.imd_strongest;
  return (
    <div className="fade-in">
      <div className="hero-card">
        <div>
          <h1>{village || 'Maharashtra'} — {record.district || district}</h1>
          <p>{t('app_subtitle')}</p>
        </div>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          <button className="btn btn-sos" onClick={onOpenSos}>
            <AlertTriangle size={14} /> SOS
          </button>
          <button className="btn btn-primary" onClick={() => setPage('ROUTE')}>
            <Navigation size={14} /> {cleanText(t('qa_route_btn'))}
          </button>
          <button className="btn" onClick={() => setPage('FACILITIES')}>
            <Building2 size={14} /> {cleanText(t('qa_facilities_btn'))}
          </button>
        </div>
      </div>

      <div className="grid-2" style={{ marginBottom: '16px' }}>
        <div className={`alert-box ${imdStrong ? 'alert-warn' : 'alert-success'}`} style={{ marginBottom: 0 }}>
          {imdStrong
            ? `Official IMD (${imdStrong.severity}): ${imdStrong.event}`
            : t('no_active_imd_warning', { district: record.district || district })}
        </div>
        <div
          className={`alert-box ${gisRisk === 'CRITICAL' ? 'alert-danger' : gisRisk === 'WARNING' ? 'alert-warn' : 'alert-success'}`}
          style={{ marginBottom: 0 }}
        >
          {gisRisk === 'CRITICAL'
            ? `High Flood & Access Risk (${flood.toFixed(1)}% flood area): Prepare emergency kit, verify your evacuation route, and use SOS if water rises.`
            : gisRisk === 'WARNING'
            ? `Elevated Flood Risk (${flood.toFixed(1)}% flood area): Keep your evacuation route to the nearest hospital or relief office ready.`
            : `Normal Baseline (${flood.toFixed(2)}% flood area): Continue monitoring local weather and keep emergency helplines handy.`}
        </div>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-title">{t('vulnerability_score')}</div>
          <div className="kpi-value">{vuln.toFixed(1)}</div>
          <div className="kpi-sub">Scale 0-100</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-title">{t('inundation_footprint')}</div>
          <div className="kpi-value">{flood.toFixed(2)}%</div>
          <div className="kpi-sub">Flooded village area</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-title">{t('nearest_healthcare')}</div>
          <div className="kpi-value">{hospDist.toFixed(2)} km</div>
          <div className="kpi-sub">Nearest medical unit</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-title">{t('welfare_priority')}</div>
          <div className="kpi-value">{record.welfare_priority || 'Moderate'}</div>
          <div className="kpi-sub">Community tier</div>
        </div>
      </div>

      <div className="grid-map">
        <div className="card">
          <GisMap
            selectedDistrict={district}
            selectedVillage={village}
            centroid={detail?.centroid}
            bounds={detail?.bounds}
            height={440}
            onSelectVillage={onSelectVillage}
            t={t}
          />
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div className="card card-interactive">
            <div style={{ fontSize: '11px', fontWeight: 700, color: '#1e3a5f', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '6px' }}>
              {t('nearest_help_title')}
            </div>
            <div style={{ fontWeight: 700, fontSize: '14.5px', marginBottom: '3px' }}>
              {nearestHosp ? nearestHosp.facility_name : 'Loading nearest hospital...'}
            </div>
            <div style={{ fontSize: '12.5px', color: '#64748b', marginBottom: '10px' }}>
              {nearestHosp
                ? `${Number(nearestHosp.user_distance_km || 0).toFixed(2)} km away | ${nearestHosp.district}`
                : 'Calculating proximity...'}
            </div>
            <div style={{ display: 'flex', gap: '8px' }}>
              <button
                className="btn btn-sm btn-primary"
                style={{ flex: 1 }}
                disabled={!nearestHosp}
                onClick={() => {
                  if (nearestHosp) setPreselectedFacility(nearestHosp.facility_name);
                  setPage('ROUTE');
                }}
              >
                <Navigation size={13} /> {cleanText(t('qa_route_btn'))}
              </button>
              <button className="btn btn-sm" onClick={() => setPage('FACILITIES')}>
                {cleanText(t('qa_facilities_btn'))}
              </button>
            </div>
          </div>

          <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                <span style={{ fontSize: '11px', fontWeight: 700, color: '#1e3a5f', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                  {t('live_weather_title')}
                </span>
                {wSource && <span className="badge badge-info">{wSource}</span>}
              </div>
              <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px' }}>
                <span style={{ fontSize: '26px', fontWeight: 700, fontVariantNumeric: 'tabular-nums' }}>
                  {wHome.temperature_c != null ? `${Number(wHome.temperature_c).toFixed(1)}°C` : '--'}
                </span>
                <span style={{ fontSize: '13px', color: '#475569', textTransform: 'capitalize' }}>
                  {wHome.description || 'Fetching live weather'}
                </span>
              </div>
              <div style={{ display: 'flex', gap: '12px', marginTop: '6px', fontSize: '12px', color: '#64748b' }}>
                <span>Humidity: <strong style={{ color: '#0f172a' }}>{wHome.humidity_pct ?? '--'}%</strong></span>
                <span>Wind: <strong style={{ color: '#0f172a' }}>{wHome.wind_speed_ms ?? '--'} m/s</strong></span>
                <span>Rain (1h): <strong style={{ color: '#0f172a' }}>{Number(liveData?.weather?.rainfall?.last_1h_mm ?? 0).toFixed(1)} mm</strong></span>
              </div>
            </div>

            <div style={{ borderTop: '1px solid #e2e8f0', paddingTop: '12px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                <span style={{ fontSize: '11px', fontWeight: 700, color: '#1e3a5f', textTransform: 'uppercase', letterSpacing: '0.05em', display: 'flex', alignItems: 'center', gap: '5px' }}>
                  <Mountain size={13} /> {t('terrain_landslide_risk')}
                </span>
                {detail?.terrain?.terrain_class && (
                  <span className={`badge ${detail.terrain.terrain_class.includes('Low-Lying') || detail.terrain.terrain_class.includes('Steep') ? 'badge-warning' : 'badge-success'}`}>
                    {detail.terrain.terrain_class}
                  </span>
                )}
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px' }}>
                <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '8px', padding: '8px 10px' }}>
                  <div style={{ fontSize: '10.5px', color: '#64748b', fontWeight: 600 }}>{t('elevation_label')}</div>
                  <div style={{ fontSize: '14px', fontWeight: 700, marginTop: '2px' }}>
                    {detail?.terrain?.elevation_m != null ? `${detail.terrain.elevation_m} m` : '--'}
                  </div>
                </div>
                <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '8px', padding: '8px 10px' }}>
                  <div style={{ fontSize: '10.5px', color: '#64748b', fontWeight: 600 }}>{t('slope_label')}</div>
                  <div style={{ fontSize: '14px', fontWeight: 700, marginTop: '2px' }}>
                    {detail?.terrain?.local_slope_deg != null ? `${detail.terrain.local_slope_deg}°` : '--'}
                  </div>
                </div>
                <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '8px', padding: '8px 10px' }}>
                  <div style={{ fontSize: '10.5px', color: '#64748b', fontWeight: 600 }}>{t('landslides_label')}</div>
                  <div style={{ fontSize: '14px', fontWeight: 700, marginTop: '2px' }}>
                    {detail?.landslide_proximity?.events_within_radius ?? 0} <span style={{ fontSize: '11px', fontWeight: 500, color: '#64748b' }}>(10 km)</span>
                  </div>
                </div>
              </div>
            </div>

            <div style={{ borderTop: '1px solid #e2e8f0', paddingTop: '12px' }}>
              <div style={{ fontSize: '11px', fontWeight: 700, color: '#1e3a5f', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '5px' }}>
                <PhoneCall size={13} /> {t('emergency_contacts_title')}
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px' }}>
                <a className="btn btn-sm" href="tel:112" style={{ textDecoration: 'none', flexDirection: 'column', gap: '1px', padding: '7px 6px' }}>
                  <span style={{ fontSize: '10px', color: '#64748b' }}>Emergency</span>
                  <strong>112</strong>
                </a>
                <a className="btn btn-sm" href="tel:1077" style={{ textDecoration: 'none', flexDirection: 'column', gap: '1px', padding: '7px 6px' }}>
                  <span style={{ fontSize: '10px', color: '#64748b' }}>District DDMA</span>
                  <strong>1077</strong>
                </a>
                <a className="btn btn-sm" href="tel:108" style={{ textDecoration: 'none', flexDirection: 'column', gap: '1px', padding: '7px 6px' }}>
                  <span style={{ fontSize: '10px', color: '#64748b' }}>Ambulance</span>
                  <strong>108</strong>
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
