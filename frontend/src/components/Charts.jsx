import React from 'react';

export function DistrictComparisonChart({ villages, t }) {
  const groups = {};
  villages.forEach((v) => {
    const d = v.district || 'Unknown';
    if (!groups[d]) groups[d] = { count: 0, vuln: 0, gap: 0, flood: 0 };
    groups[d].count += 1;
    groups[d].vuln += Number(v.vulnerability_score || 0);
    groups[d].gap += Number(v.service_gap_score || 0);
    groups[d].flood += Number(v.flood_exposure_pct || 0);
  });

  const rows = Object.entries(groups).map(([district, g]) => ({
    district,
    vuln: g.count ? g.vuln / g.count : 0,
    gap: g.count ? g.gap / g.count : 0,
    flood: g.count ? g.flood / g.count : 0,
  }));

  return (
    <div className="card">
      <div style={{ fontWeight: 800, fontSize: '14px', marginBottom: '4px' }}>{t('comparative_district_title')}</div>
      <div style={{ fontSize: '12px', color: '#64748b', marginBottom: '12px' }}>{t('comparative_district_sub')}</div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
        {rows.map((r) => (
          <div key={r.district}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', fontWeight: 700, marginBottom: '4px' }}>
              <span>{r.district}</span>
              <span style={{ color: '#64748b' }}>
                Vuln: {r.vuln.toFixed(1)} | Gap: {r.gap.toFixed(1)} | Flood: {r.flood.toFixed(2)}%
              </span>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
              <div style={{ background: '#f1f5f9', borderRadius: '6px', height: '10px', overflow: 'hidden' }}>
                <div style={{ width: `${Math.min(100, r.vuln)}%`, background: '#0284c7', height: '100%' }} />
              </div>
              <div style={{ background: '#f1f5f9', borderRadius: '6px', height: '10px', overflow: 'hidden' }}>
                <div style={{ width: `${Math.min(100, r.gap)}%`, background: '#d97706', height: '100%' }} />
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function VulnerabilityTierChart({ villages, t }) {
  let high = 0;
  let mod = 0;
  let low = 0;
  villages.forEach((v) => {
    const score = Number(v.vulnerability_score || 0);
    if (score >= 50) high += 1;
    else if (score >= 30) mod += 1;
    else low += 1;
  });
  const total = Math.max(1, villages.length);
  const tiers = [
    { label: t('high_vulnerability'), count: high, color: '#dc2626' },
    { label: t('moderate_vulnerability'), count: mod, color: '#d97706' },
    { label: t('baseline_vulnerability'), count: low, color: '#059669' },
  ];

  return (
    <div className="card">
      <div style={{ fontWeight: 800, fontSize: '14px', marginBottom: '4px' }}>{t('regional_vuln_dist_title')}</div>
      <div style={{ fontSize: '12px', color: '#64748b', marginBottom: '12px' }}>{t('regional_vuln_dist_sub')}</div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
        {tiers.map((tier) => {
          const pct = (tier.count / total) * 100;
          return (
            <div key={tier.label}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', fontWeight: 700, marginBottom: '4px' }}>
                <span>{tier.label}</span>
                <span>{tier.count} ({pct.toFixed(1)}%)</span>
              </div>
              <div style={{ background: '#f1f5f9', borderRadius: '8px', height: '12px', overflow: 'hidden' }}>
                <div style={{ width: `${pct}%`, background: tier.color, height: '100%' }} />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
