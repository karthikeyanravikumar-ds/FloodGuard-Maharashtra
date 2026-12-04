import React, { useEffect, useMemo, useState } from 'react';
import { Navigation, Compass, Download, Search, Activity, Mountain } from 'lucide-react';
import { api } from '../api';
import { cleanText } from '../utils/text';
import GisMap from '../components/GisMap';
import RouteSimulator from '../components/RouteSimulator';
import { DistrictComparisonChart, VulnerabilityTierChart } from '../components/Charts';
import TacticalDirectives from '../components/TacticalDirectives';

function exportCsv(rows, filename) {
  if (!rows.length) return;
  const headers = Object.keys(rows[0]);
  const csv = [
    headers.join(','),
    ...rows.map((r) => headers.map((h) => JSON.stringify(r[h] ?? '')).join(',')),
  ].join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export default function AdminView({
  section,
  setSection,
  villages,
  summary,
  district,
  priority,
  setPriority,
  village,
  detail,
  facilities,
  language,
  t,
  onSelectVillage,
  preselectedFacility,
  setPreselectedFacility,
}) {
  const [search, setSearch] = useState('');
  const [analysisMode, setAnalysisMode] = useState('DEFAULT');
  const [liveData, setLiveData] = useState(null);
  const [connectors, setConnectors] = useState([]);

  const record = detail?.record || villages[0] || {};

  useEffect(() => {
    if (section === 'EMERGENCY OPERATIONS') {
      const targetDist = district === 'All Districts' ? (record.district || 'Gadchiroli') : district;
      api.getLiveTelemetry(targetDist, record.latitude || 20.1, record.longitude || 79.3)
        .then(setLiveData)
        .catch(() => {});
      api.getSystemAudit()
        .then((res) => setConnectors(res.connectors || []))
        .catch(() => {});
    }
  }, [section, district, record.district]);

  const filteredLedger = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return villages;
    return villages.filter(
      (v) =>
        String(v.village || '').toLowerCase().includes(q) ||
        String(v.district || '').toLowerCase().includes(q)
    );
  }, [villages, search]);

  const districtLabel =
    district === 'All Districts'
      ? t('study_districts_label')
      : t('single_district_label', { district });

  const renderLedgerTable = (rows, filename = 'priority_communities.csv') => (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px', gap: '10px', flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
          <div className="search-wrap">
            <span className="search-icon"><Search size={13} /></span>
            <input
              type="text"
              className="search-input"
              placeholder={t('select_village')}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="pill-select"
            value={priority}
            onChange={(e) => setPriority(e.target.value)}
            aria-label="Filter by Priority"
          >
            <option value="All Priorities">{t('all_priorities')}</option>
            <option value="High">{t('priority_high')}</option>
            <option value="Moderate">{t('priority_moderate')}</option>
            <option value="Low">{t('priority_low')}</option>
          </select>
        </div>
        <button className="btn btn-sm" onClick={() => exportCsv(rows, filename)}>
          <Download size={13} /> {cleanText(t('export_csv_btn'))}
        </button>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>{t('col_priority_rank')}</th>
              <th>{t('col_village')}</th>
              <th>{t('col_district')}</th>
              <th>{t('col_welfare_priority')}</th>
              <th>{t('col_vulnerability_score')}</th>
              <th>{t('col_flood_exposure_pct')}</th>
              <th>{t('col_hospital_dist_km')}</th>
              <th>{t('col_service_gap_score')}</th>
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, 50).map((r) => {
              const isActive = r.village === village;
              return (
                <tr
                  key={`${r.village}-${r.district}`}
                  className={`row-clickable ${isActive ? 'row-active' : ''}`}
                  tabIndex={0}
                  onClick={() => onSelectVillage(r.village, r.district)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      onSelectVillage(r.village, r.district);
                    }
                  }}
                >
                  <td><strong>#{r.priority_rank}</strong></td>
                  <td><strong>{r.village}</strong></td>
                  <td>{r.district}</td>
                  <td>
                    <span className={`badge badge-${String(r.welfare_priority || 'low').toLowerCase()}`}>
                      {r.welfare_priority}
                    </span>
                  </td>
                  <td>{Number(r.vulnerability_score || 0).toFixed(1)}</td>
                  <td>{Number(r.flood_exposure_pct || 0).toFixed(2)}%</td>
                  <td>{Number(r.hospital_dist_km || 0).toFixed(2)} km</td>
                  <td>{Number(r.service_gap_score || 0).toFixed(1)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );

  if (section === 'TACTICAL DIRECTIVES') {
    return (
      <div className="fade-in">
        <div className="hero-card">
          <div>
            <h1>{t('admin_tactical_directives_title')} — {village}</h1>
            <p>{t('admin_tactical_directives_desc')}</p>
          </div>
          <span className="badge badge-info">{t('tactical_directives_badge')}</span>
        </div>
        <TacticalDirectives record={record} village={village} district={district} language={language} t={t} />
      </div>
    );
  }

  if (section === 'GIS INTELLIGENCE') {
    return (
      <div className="fade-in">
        <div className="hero-card">
          <div>
            <h1>{t('gis_command_map_title')}</h1>
            <p>{t('gis_command_map_desc')}</p>
          </div>
          <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
            {['DEFAULT', 'FLOOD_EXPOSURE', 'VULNERABILITY', 'SERVICE_GAP'].map((m) => (
              <button
                key={m}
                className={`btn btn-sm ${analysisMode === m ? 'btn-primary' : ''}`}
                onClick={() => setAnalysisMode(m)}
              >
                {m === 'DEFAULT'
                  ? 'Multi-Layer'
                  : m === 'FLOOD_EXPOSURE'
                  ? 'Flood'
                  : m === 'VULNERABILITY'
                  ? 'Vulnerability'
                  : 'Service Gaps'}
              </button>
            ))}
          </div>
        </div>
        <div className="card">
          <GisMap
            selectedDistrict={district}
            selectedVillage={village}
            centroid={detail?.centroid}
            bounds={detail?.bounds}
            analysisMode={analysisMode}
            showRoads={false}
            height={560}
            onSelectVillage={onSelectVillage}
            t={t}
          />
        </div>
      </div>
    );
  }

  if (section === 'FACILITIES') {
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
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                <span className="badge badge-info">{f.facility_type}</span>
                <strong style={{ color: '#1e3a5f' }}>{Number(f.user_distance_km || 0).toFixed(2)} km</strong>
              </div>
              <div style={{ fontWeight: 700, fontSize: '14.5px', marginBottom: '4px' }}>{f.facility_name}</div>
              <div style={{ fontSize: '12px', color: '#64748b', marginBottom: '12px' }}>{f.district}</div>
              <button
                className="btn btn-sm btn-primary"
                style={{ width: '100%' }}
                onClick={() => {
                  setPreselectedFacility(f.facility_name);
                  setSection('EMERGENCY OPERATIONS');
                }}
              >
                <Navigation size={13} /> {t('route_diagnostic_badge')}
              </button>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (section === 'EMERGENCY OPERATIONS') {
    const imdStrong = liveData?.imd_strongest;
    const sachetAlerts = liveData?.sachet?.alerts || [];
    return (
      <div className="fade-in">
        <div className="hero-card">
          <div>
            <h1>{t('route_simulator_title')} — {village}</h1>
            <p>{t('route_simulator_desc')}</p>
          </div>
          <span className="badge badge-info">{t('route_diagnostic_badge')}</span>
        </div>

        <div className="grid-2" style={{ marginBottom: '16px' }}>
          <div className="card">
            <div style={{ fontWeight: 700, marginBottom: '8px' }}>{t('official_bulletins_title')}</div>
            {imdStrong ? (
              <div className="alert-box alert-warn">
                <strong>IMD {imdStrong.severity}:</strong> {imdStrong.event} — {imdStrong.headline}
              </div>
            ) : (
              <div className="alert-box alert-success">{t('no_active_imd_warning', { district: record.district || district })}</div>
            )}
            {sachetAlerts.length > 0 ? (
              sachetAlerts.slice(0, 2).map((sa, idx) => (
                <div className="alert-box alert-warn" key={idx}>
                  <strong>SACHET:</strong> {sa.event}
                </div>
              ))
            ) : (
              <div className="alert-box alert-info">{t('no_active_sachet_alert', { district: record.district || district })}</div>
            )}
          </div>

          {connectors.length > 0 && (
            <div className="card">
              <div style={{ fontWeight: 700, fontSize: '13.5px', marginBottom: '10px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Activity size={15} /> {t('live_connectors_title')}
              </div>
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                {connectors.map((c) => (
                  <div
                    key={c.name}
                    style={{
                      padding: '6px 10px',
                      borderRadius: '8px',
                      border: '1px solid #e2e8f0',
                      background: '#f8fafc',
                      fontSize: '12px',
                    }}
                  >
                    <span className={`badge ${c.status === 'LIVE' ? 'badge-success' : c.status === 'STANDBY' ? 'badge-warning' : 'badge-high'}`} style={{ marginRight: '6px' }}>
                      {c.status}
                    </span>
                    <strong>{c.name}</strong>
                  </div>
                ))}
              </div>
            </div>
          )}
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
          buttonLabel={t('btn_run_route_diagnostic')}
        />
      </div>
    );
  }

  // OVERVIEW
  const topFlagged = villages.slice(0, 5);

  return (
    <div className="fade-in">
      <div className="hero-card">
        <div>
          <h1>{t('admin_command_center')}</h1>
          <p>{t('admin_command_subtitle')}</p>
        </div>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          <button className="btn btn-primary" onClick={() => setSection('TACTICAL DIRECTIVES')}>
            <Compass size={14} /> {t('tactical_directives_badge')}
          </button>
          <button className="btn" onClick={() => setSection('EMERGENCY OPERATIONS')}>
            <Navigation size={14} /> {t('route_diagnostic_badge')}
          </button>
        </div>
      </div>

      <div className="card" style={{ marginBottom: '16px', borderLeft: '3px solid #1d4ed8' }}>
        <div style={{ fontSize: '10.5px', fontWeight: 700, color: '#1d4ed8', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '4px' }}>
          {t('regional_snapshot_title')}
        </div>
        <div style={{ fontSize: '13.5px', lineHeight: 1.55, color: '#334155' }}>
          {t('regional_snapshot_tmpl', {
            count: summary.total_villages || 0,
            district: districtLabel,
            high_vuln: summary.high_vulnerability || 0,
            flood_exposed: summary.flood_exposed || 0,
            high_service_gap: summary.high_service_gaps || 0,
            hosp_count: summary.mapped_healthcare || 15,
            shelter_count: summary.mapped_shelters || 0,
          })}
        </div>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-title">{t('kpi_assessed_villages')}</div>
          <div className="kpi-value">{summary.total_villages ?? 0}</div>
          <div className="kpi-sub">{t('kpi_assessed_sub')}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-title">{t('kpi_high_vulnerability')}</div>
          <div className="kpi-value" style={{ color: '#b91c1c' }}>{summary.high_vulnerability ?? 0}</div>
          <div className="kpi-sub">{t('kpi_high_vuln_sub')}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-title">{t('kpi_flood_exposed')}</div>
          <div className="kpi-value" style={{ color: '#1d4ed8' }}>{summary.flood_exposed ?? 0}</div>
          <div className="kpi-sub">{t('kpi_flood_exposed_sub')}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-title">{t('kpi_high_service_gaps')}</div>
          <div className="kpi-value" style={{ color: '#b45309' }}>{summary.high_service_gaps ?? 0}</div>
          <div className="kpi-sub">{t('kpi_high_gaps_sub')}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-title">{t('kpi_high_welfare_priority')}</div>
          <div className="kpi-value">{summary.high_welfare_priority ?? 0}</div>
          <div className="kpi-sub">{t('kpi_high_welfare_sub')}</div>
        </div>
      </div>

      <div className="grid-map">
        <div className="card">
          <div style={{ fontSize: '11.5px', fontWeight: 700, color: '#1e3a5f', textTransform: 'uppercase', letterSpacing: '0.04em', marginBottom: '10px' }}>
            {t('geospatial_command_map_title', { village })}
          </div>
          <GisMap
            selectedDistrict={district}
            selectedVillage={village}
            centroid={detail?.centroid}
            bounds={detail?.bounds}
            analysisMode={analysisMode}
            height={420}
            onSelectVillage={onSelectVillage}
            t={t}
          />
        </div>

        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div style={{ fontSize: '11px', fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            {t('community_profile_title')}
          </div>
          <div>
            <div style={{ fontSize: '19px', fontWeight: 700 }}>{record.village || village}</div>
            <div style={{ fontSize: '12.5px', color: '#64748b' }}>
              {record.district} | {t('residents_label')}: {Number(record.total_popu || 0).toLocaleString()}
            </div>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
            <div className="kpi-card">
              <div className="kpi-title">{t('vulnerability_score')}</div>
              <div className="kpi-value" style={{ fontSize: '18px' }}>{Number(record.vulnerability_score || 0).toFixed(1)}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-title">{t('inundation_footprint')}</div>
              <div className="kpi-value" style={{ fontSize: '18px' }}>{Number(record.flood_exposure_pct || 0).toFixed(2)}%</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-title">{t('civil_service_gap')}</div>
              <div className="kpi-value" style={{ fontSize: '18px' }}>{Number(record.service_gap_score || 0).toFixed(1)}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-title">{t('nearest_healthcare')}</div>
              <div className="kpi-value" style={{ fontSize: '18px' }}>{Number(record.hospital_dist_km || 0).toFixed(2)} km</div>
            </div>
          </div>
          <div className="alert-box alert-info" style={{ marginBottom: 0, fontSize: '12.5px' }}>
            <strong style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}><Mountain size={13} /> {t('terrain_landslide_risk')}:</strong>{' '}
            {detail?.terrain?.elevation_m != null ? `${detail.terrain.elevation_m} m` : '--'} ({detail?.terrain?.terrain_class || 'DEM'}) |{' '}
            {t('slope_label')}: {detail?.terrain?.local_slope_deg != null ? `${detail.terrain.local_slope_deg}°` : '--'} |{' '}
            {t('landslides_label')}: <strong>{detail?.landslide_proximity?.events_within_radius ?? 0}</strong>
          </div>
          <div
            className={`alert-box ${
              Number(record.vulnerability_score || 0) >= 50 && Number(record.flood_exposure_pct || 0) >= 5
                ? 'alert-danger'
                : Number(record.vulnerability_score || 0) >= 50 || Number(record.service_gap_score || 0) >= 50
                ? 'alert-warn'
                : 'alert-success'
            }`}
            style={{ marginBottom: 0, fontSize: '12.5px' }}
          >
            <strong>{t('operational_action_label')}:</strong>{' '}
            {Number(record.vulnerability_score || 0) >= 50 && Number(record.flood_exposure_pct || 0) >= 5
              ? 'Immediate evacuation readiness, boat/rescue & medical deployment.'
              : Number(record.vulnerability_score || 0) >= 50 || Number(record.service_gap_score || 0) >= 50
              ? 'Pre-position mobile medical units, potable water & temporary shelter.'
              : 'Routine monsoon monitoring & community alert readiness.'}
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginTop: 'auto' }}>
            <button className="btn btn-primary" onClick={() => setSection('TACTICAL DIRECTIVES')}>
              <Compass size={14} /> {t('tactical_directives_badge')}
            </button>
            <button className="btn" onClick={() => setSection('EMERGENCY OPERATIONS')}>
              <Navigation size={14} /> {t('route_diagnostic_badge')}
            </button>
          </div>
        </div>
      </div>

      <div className="grid-2" style={{ marginTop: '18px' }}>
        <DistrictComparisonChart villages={villages} t={t} />
        <VulnerabilityTierChart villages={villages} t={t} />
      </div>

      <div className="section-header">
        <h3>{t('communities_closer_assessment')}</h3>
        <p>{t('top_assessed_sub')}</p>
      </div>
      <div className="grid-5" style={{ marginBottom: '18px' }}>
        {topFlagged.map((r) => (
          <div
            className="card card-interactive"
            key={r.village}
            style={{ borderTop: '3px solid #b91c1c', cursor: 'pointer' }}
            onClick={() => onSelectVillage(r.village, r.district)}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
              <span className="badge badge-high">#{r.priority_rank} {t('priority_rank_label')}</span>
              <span className={`badge badge-${String(r.welfare_priority || 'low').toLowerCase()}`}>{r.welfare_priority}</span>
            </div>
            <div style={{ fontWeight: 700, fontSize: '15px' }}>{r.village}</div>
            <div style={{ fontSize: '12px', color: '#64748b', marginBottom: '8px' }}>{r.district}</div>
            <div style={{ fontSize: '12px', display: 'flex', flexDirection: 'column', gap: '3px' }}>
              <div>{t('vulnerability_score')}: <strong>{Number(r.vulnerability_score || 0).toFixed(1)}</strong></div>
              <div>{t('inundation_area')}: <strong>{Number(r.flood_exposure_pct || 0).toFixed(2)}%</strong></div>
              <div>{t('civil_service_deficit')}: <strong>{Number(r.service_gap_score || 0).toFixed(1)}</strong></div>
            </div>
          </div>
        ))}
      </div>

      <div className="section-header">
        <h3>{t('priority_ledger_title')}</h3>
        <p>{t('priority_ledger_sub')}</p>
      </div>
      {renderLedgerTable(filteredLedger, 'priority_communities_ledger.csv')}
    </div>
  );
}
