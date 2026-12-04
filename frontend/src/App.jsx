import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Shield, Search, AlertTriangle } from 'lucide-react';
import { api } from './api';
import { FALLBACK_TRANSLATIONS } from './i18nFallback';
import { cleanText } from './utils/text';
import AdminView from './views/AdminView';
import CitizenView from './views/CitizenView';
import SosModal from './components/SosModal';

const ADMIN_SECTIONS = [
  { key: 'OVERVIEW', labelKey: 'sec_overview' },
  { key: 'TACTICAL DIRECTIVES', labelKey: 'sec_tactical_directives' },
  { key: 'GIS INTELLIGENCE', labelKey: 'sec_gis_intelligence' },
  { key: 'FACILITIES', labelKey: 'sec_facilities' },
  { key: 'EMERGENCY OPERATIONS', labelKey: 'sec_emergency_operations' },
];

const CITIZEN_PAGES = [
  { key: 'HOME', labelKey: 'nav_home' },
  { key: 'FLOOD MAP', labelKey: 'nav_flood_map' },
  { key: 'ROUTE', labelKey: 'nav_route' },
  { key: 'FACILITIES', labelKey: 'nav_facilities' },
  { key: 'WEATHER', labelKey: 'nav_weather' },
];

export default function App() {
  const [translations, setTranslations] = useState({ English: FALLBACK_TRANSLATIONS });
  const [language, setLanguage] = useState('English');
  const [role, setRole] = useState('CITIZEN');
  const [adminSection, setAdminSection] = useState('OVERVIEW');
  const [citizenPage, setCitizenPage] = useState('HOME');

  const [district, setDistrict] = useState('All Districts');
  const [priority, setPriority] = useState('All Priorities');
  const [village, setVillage] = useState('');

  const [villages, setVillages] = useState([]);
  const [districts, setDistricts] = useState([]);
  const [summary, setSummary] = useState({});
  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [facilities, setFacilities] = useState([]);
  const [preselectedFacility, setPreselectedFacility] = useState('');
  const [sosOpen, setSosOpen] = useState(false);

  const [searchQuery, setSearchQuery] = useState('');
  const [searchOpen, setSearchOpen] = useState(false);
  const searchRef = useRef(null);

  const t = useCallback(
    (key, vars = {}) => {
      const dict = translations[language] || translations.English || FALLBACK_TRANSLATIONS;
      let str = dict[key] ?? translations.English?.[key] ?? FALLBACK_TRANSLATIONS[key] ?? key;
      Object.entries(vars).forEach(([k, v]) => {
        str = str.replace(new RegExp(`\\{${k}(?::[^}]*)?\\}`, 'g'), String(v));
      });
      return str;
    },
    [translations, language]
  );

  useEffect(() => {
    let active = true;
    const fetchI18n = async (attempt = 0) => {
      try {
        const data = await api.getI18n();
        if (active && data?.English) {
          setTranslations(data);
        }
      } catch {
        if (active && attempt < 3) {
          setTimeout(() => fetchI18n(attempt + 1), 1000);
        }
      }
    };
    fetchI18n();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    const fetchVillages = async (attempt = 0) => {
      try {
        const res = await api.getVillages(district, priority);
        if (!active) return;
        setVillages(res.villages || []);
        setDistricts(res.districts || []);
        setSummary(res.summary || {});
        if (res.villages?.length) {
          const exists = res.villages.some((v) => v.village === village);
          if (!village || !exists) {
            setVillage(res.villages[0].village);
          }
        }
      } catch {
        if (active && attempt < 3) {
          setTimeout(() => fetchVillages(attempt + 1), 1000);
        }
      }
    };
    fetchVillages();
    return () => {
      active = false;
    };
  }, [district, priority]);

  useEffect(() => {
    if (!village) return;
    let active = true;
    setDetailLoading(true);
    Promise.all([
      api.getVillageDetail(village, district).catch(() => null),
      api.getFacilities(village, district).catch(() => ({ facilities: [] })),
    ]).then(([det, fac]) => {
      if (!active) return;
      if (det) setDetail(det);
      setFacilities(fac?.facilities || []);
      setDetailLoading(false);
    });
    return () => {
      active = false;
    };
  }, [village, district]);

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (searchRef.current && !searchRef.current.contains(e.target)) {
        setSearchOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const searchMatches = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const list = q
      ? villages.filter(
          (v) =>
            String(v.village || '').toLowerCase().includes(q) ||
            String(v.district || '').toLowerCase().includes(q)
        )
      : villages;
    return list.slice(0, 12);
  }, [villages, searchQuery]);

  const handleSelectVillage = useCallback(
    (vName, dName) => {
      if (dName && district !== 'All Districts' && district !== dName) {
        setDistrict(dName);
      }
      setVillage(vName);
      setSearchQuery('');
      setSearchOpen(false);
    },
    [district]
  );

  return (
    <div>
      <header className="topbar">
        <div className="topbar-main">
          <div className="topbar-brand">
            <div className="brand-icon">
              <Shield size={18} />
            </div>
            <div>
              <div className="brand-name">{t('app_title')}</div>
              <div className="brand-meta">
                <span className="status-dot" />
                <span>{villages.length || 199} Villages Active</span>
              </div>
            </div>
          </div>

          <nav className="topbar-nav" aria-label="Primary Navigation">
            {role === 'ADMIN'
              ? ADMIN_SECTIONS.map((s) => (
                  <button
                    key={s.key}
                    className={`top-tab ${adminSection === s.key ? 'active' : ''}`}
                    onClick={() => setAdminSection(s.key)}
                  >
                    {cleanText(t(s.labelKey))}
                  </button>
                ))
              : CITIZEN_PAGES.map((p) => (
                  <button
                    key={p.key}
                    className={`top-tab ${citizenPage === p.key ? 'active' : ''}`}
                    onClick={() => setCitizenPage(p.key)}
                  >
                    {cleanText(t(p.labelKey))}
                  </button>
                ))}
          </nav>

          <button className="btn btn-sm btn-sos" onClick={() => setSosOpen(true)}>
            <AlertTriangle size={13} /> SOS
          </button>
        </div>

        <div className="topbar-sub">
          <div className="topbar-sub-inner">
            <div className="topbar-controls">
              <div className="search-wrap" ref={searchRef}>
                <span className="search-icon">
                  <Search size={14} />
                </span>
                <input
                  className="search-input"
                  type="text"
                  value={searchOpen ? searchQuery : village || ''}
                  placeholder={t('select_village')}
                  aria-label="Search Village"
                  onFocus={() => {
                    setSearchOpen(true);
                    setSearchQuery('');
                  }}
                  onChange={(e) => {
                    setSearchQuery(e.target.value);
                    setSearchOpen(true);
                  }}
                />
                {searchOpen && (
                  <div className="search-dropdown">
                    {searchMatches.length === 0 ? (
                      <div style={{ padding: '10px', fontSize: '12.5px', color: '#64748b' }}>No villages found</div>
                    ) : (
                      searchMatches.map((v) => (
                        <button
                          key={`${v.village}-${v.district}`}
                          className="search-item"
                          onClick={() => handleSelectVillage(v.village, v.district)}
                        >
                          <strong>{v.village}</strong>
                          <span style={{ fontSize: '11.5px', color: '#64748b' }}>{v.district}</span>
                        </button>
                      ))
                    )}
                  </div>
                )}
              </div>

              <select
                className="pill-select"
                value={district}
                onChange={(e) => setDistrict(e.target.value)}
                aria-label="District"
              >
                <option value="All Districts">{t('all_districts')}</option>
                {districts.map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>

            <div className="topbar-controls">
              <div className="mode-switch" role="group" aria-label="Platform Mode">
                <button className={role === 'CITIZEN' ? 'active' : ''} onClick={() => setRole('CITIZEN')}>
                  {t('role_citizen')}
                </button>
                <button className={role === 'ADMIN' ? 'active' : ''} onClick={() => setRole('ADMIN')}>
                  {t('role_administrator')}
                </button>
              </div>

              <select
                className="pill-select"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                aria-label="Language"
              >
                <option value="English">EN</option>
                <option value="Marathi">मराठी</option>
                <option value="Hindi">हिंदी</option>
              </select>
            </div>
          </div>
        </div>
      </header>

      <main className={`workspace ${detailLoading ? 'loading-dim' : ''}`}>
        {role === 'ADMIN' ? (
          <AdminView
            section={adminSection}
            setSection={setAdminSection}
            villages={villages}
            summary={summary}
            district={district}
            priority={priority}
            setPriority={setPriority}
            village={village}
            detail={detail}
            facilities={facilities}
            language={language}
            t={t}
            onSelectVillage={handleSelectVillage}
            preselectedFacility={preselectedFacility}
            setPreselectedFacility={setPreselectedFacility}
          />
        ) : (
          <CitizenView
            page={citizenPage}
            setPage={setCitizenPage}
            district={district}
            village={village}
            detail={detail}
            facilities={facilities}
            t={t}
            onSelectVillage={handleSelectVillage}
            preselectedFacility={preselectedFacility}
            setPreselectedFacility={setPreselectedFacility}
            onOpenSos={() => setSosOpen(true)}
          />
        )}

        <SosModal
          open={sosOpen}
          onClose={() => setSosOpen(false)}
          village={village}
          district={detail?.record?.district || district}
          t={t}
        />

        <footer className="disclaimer">{t('disclaimer_text')}</footer>
      </main>
    </div>
  );
}
