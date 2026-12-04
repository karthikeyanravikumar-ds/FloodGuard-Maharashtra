import React, { useEffect, useState } from 'react';
import { RefreshCw, ClipboardList } from 'lucide-react';
import { api } from '../api';

export default function TacticalDirectives({ record, village, district, language, t }) {
  const [radiusKm, setRadiusKm] = useState(5);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);

  const loadDirectives = async (rKm = radiusKm) => {
    if (!village) return;
    setLoading(true);
    try {
      const res = await api.getDirectives({
        village,
        district,
        radius_km: rKm,
        language,
      });
      setData(res);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDirectives(radiusKm);
  }, [village, district, language]);

  const cov = data?.coverage;
  const dir = data?.directives;

  return (
    <div style={{ marginTop: '18px' }}>
      <div className="section-header">
        <h3 style={{ display: 'flex', alignItems: 'center', gap: '7px' }}>
          <ClipboardList size={17} /> {t('admin_scorecard_title')}
        </h3>
      </div>

      <div className="card" style={{ marginBottom: '14px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
          <div style={{ minWidth: '240px', flex: 1 }}>
            <label style={{ fontSize: '12.5px', fontWeight: 700, display: 'block', marginBottom: '6px' }}>
              {t('service_radius_slider')}: <strong>{radiusKm} km</strong>
            </label>
            <input
              type="range"
              min={2}
              max={15}
              step={1}
              value={radiusKm}
              onChange={(e) => setRadiusKm(Number(e.target.value))}
              style={{ width: '100%' }}
            />
            <div style={{ fontSize: '11.5px', color: '#64748b' }}>{t('service_radius_help')}</div>
          </div>
          <button className="btn btn-primary" onClick={() => loadDirectives(radiusKm)} disabled={loading}>
            <RefreshCw size={14} /> {loading ? 'Updating...' : t('btn_refresh_directives').replace(/^[^\w\u0900-\u097F]+/, '')}
          </button>
        </div>

        {cov && (
          <div style={{ marginTop: '14px' }}>
            <div style={{ fontSize: '11px', fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '8px' }}>
              {t('facility_matrix_title', { radius: radiusKm })}
            </div>
            <div className="grid-3">
              <div className="kpi-card">
                <div className="kpi-title">{t('healthcare_access')}</div>
                <div style={{ fontWeight: 700, marginTop: '6px', color: cov.healthcare.facility_within_radius ? '#047857' : '#b91c1c' }}>
                  {cov.healthcare.facility_within_radius
                    ? t('status_within_km', { radius: radiusKm }).replace(/^[^\w\u0900-\u097F]+/, '')
                    : t('status_exceeds_km', { radius: radiusKm }).replace(/^[^\w\u0900-\u097F><]+/, '')}
                </div>
                <div className="kpi-sub">{cov.healthcare.nearest_distance_km} km | {cov.healthcare.nearest_facility_name}</div>
              </div>

              <div className="kpi-card">
                <div className="kpi-title">{t('evacuation_shelter')}</div>
                <div style={{ fontWeight: 700, marginTop: '6px', color: cov.shelter.facility_within_radius ? '#047857' : '#b91c1c' }}>
                  {cov.shelter.facility_within_radius
                    ? t('status_within_km', { radius: radiusKm }).replace(/^[^\w\u0900-\u097F]+/, '')
                    : t('status_none_mapped').replace(/^[^\w\u0900-\u097F]+/, '')}
                </div>
                <div className="kpi-sub">{cov.shelter.nearest_facility_name}</div>
              </div>

              <div className="kpi-card">
                <div className="kpi-title">{t('school_facilities')}</div>
                <div style={{ fontWeight: 700, marginTop: '6px', color: cov.school.facility_within_radius ? '#047857' : '#b91c1c' }}>
                  {cov.school.facility_within_radius
                    ? t('status_schools_count', { count: cov.school.facility_count }).replace(/^[^\w\u0900-\u097F]+/, '')
                    : t('status_schools_none').replace(/^[^\w\u0900-\u097F]+/, '')}
                </div>
              </div>

              <div className="kpi-card">
                <div className="kpi-title">{t('dedicated_hostel')}</div>
                <div style={{ fontWeight: 700, marginTop: '6px', color: cov.hostel.facility_within_radius ? '#047857' : '#b45309' }}>
                  {cov.hostel.facility_within_radius
                    ? t('status_present').replace(/^[^\w\u0900-\u097F]+/, '')
                    : t('status_no_hostel').replace(/^[^\w\u0900-\u097F]+/, '')}
                </div>
              </div>

              <div className="kpi-card">
                <div className="kpi-title">{t('potable_water')}</div>
                <div style={{ fontWeight: 700, marginTop: '6px', color: cov.water.has_gap ? '#b91c1c' : '#047857' }}>
                  {cov.water.has_gap
                    ? t('status_deficit', { score: cov.water.gap_score }).replace(/^[^\w\u0900-\u097F]+/, '')
                    : t('status_adequate').replace(/^[^\w\u0900-\u097F]+/, '')}
                </div>
              </div>

              <div className="kpi-card">
                <div className="kpi-title">{t('road_network')}</div>
                <div style={{ fontWeight: 700, marginTop: '6px', color: cov.road_access.has_gap ? '#b45309' : '#047857' }}>
                  {cov.road_access.has_gap
                    ? t('status_low_access', { score: cov.road_access.accessibility_score }).replace(/^[^\w\u0900-\u097F]+/, '')
                    : t('status_access_score', { score: cov.road_access.accessibility_score }).replace(/^[^\w\u0900-\u097F]+/, '')}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {dir && (
        <div className="grid-2">
          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
              <span style={{ fontSize: '12px', fontWeight: 700, color: '#1e3a5f', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                {t('explainable_ai_title')}
              </span>
              <span className="badge badge-info">
                {String(dir.source || '').includes('GEMINI') ? 'Gemini AI' : 'Rule Engine'}
              </span>
            </div>
            <p style={{ fontSize: '13.5px', lineHeight: 1.55, margin: '0 0 10px 0' }}>{dir.priority_summary}</p>
            <div style={{ fontSize: '12.5px', fontWeight: 700, marginBottom: '6px' }}>{t('key_contributing_drivers')}</div>
            <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '13px', color: '#334155', lineHeight: 1.6 }}>
              {(dir.key_reasons || []).map((reason, i) => (
                <li key={i}>{reason}</li>
              ))}
            </ul>
            {dir.expected_impact && (
              <div className="alert-box alert-info" style={{ marginTop: '12px', marginBottom: 0 }}>
                {dir.expected_impact}
              </div>
            )}
          </div>

          <div className="card">
            <div style={{ fontWeight: 700, fontSize: '14px', marginBottom: '10px' }}>
              {t('immediate_directives_title').replace(/^[^\w\u0900-\u097F]+/, '')}
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {(dir.immediate_tactical_directives || []).map((d, idx) => (
                <div
                  key={idx}
                  style={{
                    border: '1px solid #e2e8f0',
                    borderLeft: `3px solid ${d.priority === 'HIGH' ? '#b91c1c' : d.priority === 'MEDIUM' ? '#b45309' : '#047857'}`,
                    borderRadius: '8px',
                    padding: '10px 12px',
                    background: '#f8fafc',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                    <span style={{ fontSize: '11px', fontWeight: 700, color: '#475569' }}>
                      {t('directive_num', { idx: idx + 1 })} | {d.category}
                    </span>
                    <span className={`badge badge-${String(d.priority || 'medium').toLowerCase()}`}>
                      {d.priority}
                    </span>
                  </div>
                  <div style={{ fontSize: '13.5px', fontWeight: 700, color: '#0f172a', marginBottom: '4px' }}>{d.action}</div>
                  <div style={{ fontSize: '12px', color: '#475569', marginBottom: '3px' }}>
                    <strong>{t('operational_context')}</strong> {d.why}
                  </div>
                  <div style={{ fontSize: '11.5px', color: '#64748b' }}>
                    <strong>{t('data_evidence')}</strong> {d.evidence}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
