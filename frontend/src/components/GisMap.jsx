import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { Layers, Building2, Mountain, Map as MapIcon, Crosshair, Route as RouteIcon } from 'lucide-react';
import { api } from '../api';

const BASEMAPS = {
  OpenStreetMap: {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}',
    attr: 'Tiles &copy; Esri',
  },
  'OpenStreetMap Classic': {
    url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
    attr: '&copy; OpenStreetMap contributors',
  },
  'Satellite (Esri)': {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attr: 'Tiles &copy; Esri',
  },
  'Terrain (OpenTopoMap)': {
    url: 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
    attr: 'Map data: &copy; OpenStreetMap contributors, SRTM | Style: &copy; OpenTopoMap',
  },
};

const MAHARASHTRA_STUDY_BOUNDS = [
  [18.6, 78.2],
  [21.9, 81.2],
];

const GLOBAL_LAYER_CACHE = {};
const GLOBAL_INFLIGHT = {};

export default function GisMap({
  selectedDistrict = 'All Districts',
  selectedVillage,
  centroid,
  bounds,
  activeRoute,
  basemap = 'OpenStreetMap',
  analysisMode = 'DEFAULT',
  showRoads = false,
  height = 460,
  onSelectVillage,
  t = (k) => k,
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const tileRef = useRef(null);
  const layersRef = useRef({});
  const routeLayerRef = useRef(null);
  const markerRef = useRef(null);
  const prevDistrictRef = useRef(selectedDistrict);
  const [layerCache, setLayerCache] = useState(() => ({ ...GLOBAL_LAYER_CACHE }));
  const [localBasemap, setLocalBasemap] = useState(basemap);
  const [localMode, setLocalMode] = useState(analysisMode);
  const [showFloodLayer, setShowFloodLayer] = useState(true);
  const [showAdminOffices, setShowAdminOffices] = useState(true);
  const [showRoadsLayer, setShowRoadsLayer] = useState(showRoads);
  const [showLandslideLayer, setShowLandslideLayer] = useState(false);

  useEffect(() => {
    setLocalBasemap(basemap);
  }, [basemap]);

  useEffect(() => {
    setLocalMode(analysisMode);
  }, [analysisMode]);

  useEffect(() => {
    setShowRoadsLayer(showRoads);
  }, [showRoads]);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current, {
      center: centroid || [20.38, 79.63],
      zoom: 9,
      minZoom: 8,
      maxZoom: 17,
      maxBounds: MAHARASHTRA_STUDY_BOUNDS,
      maxBoundsViscosity: 0.95,
      zoomControl: true,
    });
    map.fitBounds(MAHARASHTRA_STUDY_BOUNDS, { padding: [16, 16] });
    mapRef.current = map;

    const bm = BASEMAPS[localBasemap] || BASEMAPS.OpenStreetMap;
    tileRef.current = L.tileLayer(bm.url, { attribution: bm.attr }).addTo(map);
    const resizeTimer = setTimeout(() => {
      if (mapRef.current) mapRef.current.invalidateSize();
    }, 150);

    return () => {
      clearTimeout(resizeTimer);
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (tileRef.current) map.removeLayer(tileRef.current);
    const bm = BASEMAPS[localBasemap] || BASEMAPS.OpenStreetMap;
    tileRef.current = L.tileLayer(bm.url, { attribution: bm.attr }).addTo(map);
  }, [localBasemap]);

  useEffect(() => {
    let cancelled = false;
    const keys = ['study_area', 'villages', 'flood', 'rivers', 'hospitals', 'admin_offices', 'landslides'];
    keys.forEach((k) => {
      if (GLOBAL_LAYER_CACHE[k]) {
        setLayerCache((prev) => (prev[k] ? prev : { ...prev, [k]: GLOBAL_LAYER_CACHE[k] }));
        return;
      }
      if (!GLOBAL_INFLIGHT[k]) {
        GLOBAL_INFLIGHT[k] = api.getGisLayer(k)
          .then((data) => {
            if (data) GLOBAL_LAYER_CACHE[k] = data;
            return data;
          })
          .finally(() => {
            delete GLOBAL_INFLIGHT[k];
          });
      }
      GLOBAL_INFLIGHT[k]
        .then((data) => {
          if (!cancelled && data) {
            setLayerCache((prev) => ({ ...prev, [k]: data }));
          }
        })
        .catch(() => {});
    });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!showRoadsLayer || layerCache.roads) return;
    if (GLOBAL_LAYER_CACHE.roads) {
      setLayerCache((prev) => ({ ...prev, roads: GLOBAL_LAYER_CACHE.roads }));
      return;
    }
    api.getGisLayer('roads').then((data) => {
      if (data) GLOBAL_LAYER_CACHE.roads = data;
      setLayerCache((prev) => ({ ...prev, roads: data }));
    }).catch(() => {});
  }, [showRoadsLayer, layerCache.roads]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    Object.values(layersRef.current).forEach((lyr) => lyr && map.removeLayer(lyr));
    layersRef.current = {};

    const distFilter =
      selectedDistrict && selectedDistrict !== 'All Districts'
        ? selectedDistrict.toLowerCase()
        : null;

    if (layerCache.study_area) {
      layersRef.current.study_area = L.geoJSON(layerCache.study_area, {
        style: (feature) => {
          const p = feature?.properties || {};
          const dName = String(p.district || p.DISTRICT || p.dtname || '').toLowerCase();
          const isTarget = !distFilter || (dName && dName.includes(distFilter));
          return {
            color: isTarget ? '#1e3a5f' : '#94a3b8',
            weight: isTarget ? 2.2 : 1,
            fillOpacity: isTarget ? 0.03 : 0.01,
            dashArray: isTarget ? undefined : '5,5',
          };
        },
      }).addTo(map);
    }

    if (layerCache.villages) {
      const districtFeatures = [];
      layersRef.current.villages = L.geoJSON(layerCache.villages, {
        style: (feature) => {
          const p = feature?.properties || {};
          const vName = String(p.village || p.VILLAGE || '').toLowerCase();
          const dName = String(p.district || p.DISTRICT || '').toLowerCase();
          const inDistrict = !distFilter || dName === distFilter;
          const isSelected = selectedVillage && vName === selectedVillage.toLowerCase();

          let fillColor = '#64748b';
          if (localMode === 'VULNERABILITY') {
            const v = Number(p.vulnerability_score || 0);
            fillColor = v >= 50 ? '#b91c1c' : v >= 30 ? '#d97706' : '#047857';
          } else if (localMode === 'SERVICE_GAP') {
            const g = Number(p.service_gap_score || 0);
            fillColor = g >= 50 ? '#6d28d9' : g >= 30 ? '#1d4ed8' : '#047857';
          } else if (localMode === 'FLOOD_EXPOSURE') {
            const f = Number(p.flood_exposure_pct || 0);
            fillColor = f >= 5 ? '#1e40af' : f > 0 ? '#3b82f6' : '#cbd5e1';
          }

          return {
            color: isSelected ? '#b45309' : localMode === 'DEFAULT' ? (inDistrict ? '#94a3b8' : '#cbd5e1') : (inDistrict ? '#475569' : '#cbd5e1'),
            weight: isSelected ? 3.5 : inDistrict ? 0.8 : 0.4,
            fillColor: isSelected ? '#f59e0b' : fillColor,
            fillOpacity: isSelected ? 0.38 : localMode === 'DEFAULT' ? (inDistrict ? 0.06 : 0.02) : (inDistrict ? 0.36 : 0.05),
          };
        },
        onEachFeature: (feature, layer) => {
          const p = feature?.properties || {};
          const name = p.village || p.VILLAGE || 'Village';
          const dist = p.district || p.DISTRICT || '';
          const vuln = p.vulnerability_score != null ? Number(p.vulnerability_score).toFixed(1) : 'N/A';
          const floodPct = p.flood_exposure_pct != null ? Number(p.flood_exposure_pct).toFixed(1) : '0.0';
          const tier = Number(p.vulnerability_score || 0) >= 50 ? 'High Risk' : Number(p.vulnerability_score || 0) >= 30 ? 'Moderate Risk' : 'Low Risk';
          const isSelected = selectedVillage && name.toLowerCase() === selectedVillage.toLowerCase();

          if (!distFilter || dist.toLowerCase() === distFilter) {
            districtFeatures.push(layer);
          }

          layer.bindTooltip(
            `<div style="font-family:Inter,sans-serif;font-size:12px;">
              <b>${name}</b> (${dist})<br/>
              Status: <b>${tier}</b> (${vuln}/100)<br/>
              Flood Area: <b>${floodPct}%</b><br/>
              <span style="color:#64748b;font-size:11px;">Click to inspect village</span>
            </div>`,
            { sticky: true }
          );
          layer.on('mouseover', () => {
            if (!isSelected) {
              layer.setStyle({ weight: 2.4, color: '#1d4ed8', fillOpacity: 0.28 });
              layer.bringToFront();
            }
          });
          layer.on('mouseout', () => {
            if (!isSelected && layersRef.current.villages) {
              layersRef.current.villages.resetStyle(layer);
            }
          });
          layer.on('click', () => {
            if (onSelectVillage && name) {
              onSelectVillage(name, dist);
            }
          });
        },
      }).addTo(map);

      if (prevDistrictRef.current !== selectedDistrict) {
        prevDistrictRef.current = selectedDistrict;
        if (distFilter && districtFeatures.length > 0) {
          const group = L.featureGroup(districtFeatures);
          map.fitBounds(group.getBounds(), { padding: [24, 24], maxZoom: 11 });
        } else {
          map.fitBounds(MAHARASHTRA_STUDY_BOUNDS, { padding: [16, 16] });
        }
      }
    }

    if (layerCache.rivers) {
      layersRef.current.rivers = L.geoJSON(layerCache.rivers, {
        style: { color: '#0369a1', weight: 2, opacity: 0.8 },
      }).addTo(map);
    }

    if (showRoadsLayer && layerCache.roads) {
      layersRef.current.roads = L.geoJSON(layerCache.roads, {
        style: { color: '#475569', weight: 1.3, opacity: 0.7 },
      }).addTo(map);
    }

    if (showFloodLayer && layerCache.flood) {
      layersRef.current.flood = L.geoJSON(layerCache.flood, {
        style: {
          color: '#1d4ed8',
          weight: 1.8,
          fillColor: '#2563eb',
          fillOpacity: 0.55,
        },
        onEachFeature: (feature, layer) => {
          layer.bindTooltip('<b>Flood Inundation Zone</b><br/><span style="font-size:11px;">Mapped flood-prone area</span>', { sticky: true });
        },
      }).addTo(map);
    }

    if (layerCache.hospitals) {
      layersRef.current.hospitals = L.geoJSON(layerCache.hospitals, {
        pointToLayer: (feature, latlng) => {
          const p = feature?.properties || {};
          const dName = String(p.district || '').toLowerCase();
          const inDist = !distFilter || dName === distFilter;
          return L.circleMarker(latlng, {
            radius: inDist ? 6 : 4,
            fillColor: inDist ? '#b91c1c' : '#94a3b8',
            color: '#ffffff',
            weight: 1.5,
            fillOpacity: inDist ? 0.95 : 0.45,
          });
        },
        onEachFeature: (feature, layer) => {
          const p = feature?.properties || {};
          layer.bindPopup(`<b>${p.facility_name || p.name || 'Healthcare Facility'}</b><br/>Medical Facility | ${p.district || ''}`);
        },
      }).addTo(map);
    }

    if (showAdminOffices && layerCache.admin_offices) {
      layersRef.current.admin_offices = L.geoJSON(layerCache.admin_offices, {
        pointToLayer: (feature, latlng) => {
          const p = feature?.properties || {};
          const dName = String(p.district || '').toLowerCase();
          const inDist = !distFilter || dName === distFilter;
          return L.circleMarker(latlng, {
            radius: inDist ? 6.5 : 4.5,
            fillColor: inDist ? '#6d28d9' : '#a78bfa',
            color: '#ffffff',
            weight: 1.8,
            fillOpacity: inDist ? 0.95 : 0.5,
          });
        },
        onEachFeature: (feature, layer) => {
          const p = feature?.properties || {};
          layer.bindPopup(
            `<b>${p.name || 'Administration Office'}</b><br/>${p.category || ''}<br/>District: ${p.district || ''} | Helpline: <b>${p.helpline || '1077'}</b>`
          );
        },
      }).addTo(map);
    }

    if (showLandslideLayer && layerCache.landslides && Array.isArray(layerCache.landslides.features) && layerCache.landslides.features.length > 0) {
      layersRef.current.landslides = L.geoJSON(layerCache.landslides, {
        pointToLayer: (feature, latlng) =>
          L.circleMarker(latlng, {
            radius: 6,
            fillColor: '#92400e',
            color: '#fef3c7',
            weight: 1.5,
            fillOpacity: 0.9,
          }),
        style: { color: '#92400e', weight: 1.5, fillColor: '#d97706', fillOpacity: 0.35 },
        onEachFeature: (feature, layer) => {
          const p = feature?.properties || {};
          layer.bindPopup(`<b>Historical Landslide</b><br/>${p.location || p.district || ''}<br/>${p.event_date || ''}`);
        },
      }).addTo(map);
    }
  }, [layerCache, selectedDistrict, selectedVillage, localMode, showRoadsLayer, showFloodLayer, showAdminOffices, showLandslideLayer, onSelectVillage]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    if (markerRef.current) {
      map.removeLayer(markerRef.current);
      markerRef.current = null;
    }

    if (centroid && centroid.length === 2 && selectedVillage) {
      markerRef.current = L.marker(centroid, {
        icon: L.divIcon({
          className: 'selected-village-label',
          html: `<div style="background:#0f172a;color:#fff;padding:3px 8px;border-radius:6px;font-size:11px;font-weight:700;white-space:nowrap;border:1.5px solid #f59e0b;box-shadow:0 2px 8px rgba(0,0,0,0.28);transform:translate(-50%,-120%);">${selectedVillage}</div>`,
          iconSize: [0, 0],
        }),
      }).addTo(map);
    }

    if (bounds && bounds.length === 2 && !activeRoute && prevDistrictRef.current === selectedDistrict) {
      map.fitBounds(bounds, { padding: [30, 30], maxZoom: 13 });
    } else if (centroid && centroid.length === 2 && !activeRoute && prevDistrictRef.current === selectedDistrict) {
      map.setView(centroid, 12);
    }
  }, [centroid, bounds, selectedVillage, activeRoute, selectedDistrict]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (routeLayerRef.current) {
      map.removeLayer(routeLayerRef.current);
      routeLayerRef.current = null;
    }

    const coords = activeRoute?.route_coordinates;
    if (Array.isArray(coords) && coords.length > 1) {
      const latlngs = coords.map(([lon, lat]) => [lat, lon]);
      routeLayerRef.current = L.polyline(latlngs, {
        color: activeRoute.route_risk === 'HIGH' ? '#b91c1c' : '#047857',
        weight: 5,
        opacity: 0.92,
      }).addTo(map);
      map.fitBounds(routeLayerRef.current.getBounds(), { padding: [40, 40] });
    }
  }, [activeRoute]);

  const handleResetView = () => {
    const map = mapRef.current;
    if (map) {
      map.fitBounds(MAHARASHTRA_STUDY_BOUNDS, { padding: [16, 16] });
    }
  };

  const handleFocusVillage = () => {
    const map = mapRef.current;
    if (!map) return;
    if (bounds && bounds.length === 2) {
      map.fitBounds(bounds, { padding: [30, 30], maxZoom: 13 });
    } else if (centroid && centroid.length === 2) {
      map.setView(centroid, 12);
    }
  };

  return (
    <div className="map-shell">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px', marginBottom: '10px' }}>
        <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }}>
          <button className="btn btn-sm" onClick={handleFocusVillage} title="Zoom to selected village">
            <Crosshair size={13} /> {t('focus_btn') === 'focus_btn' ? 'Focus' : t('focus_btn')} {selectedVillage || ''}
          </button>
          <button className="btn btn-sm" onClick={handleResetView} title="View full 3-district Maharashtra region">
            <MapIcon size={13} /> {t('full_region_btn') === 'full_region_btn' ? 'Full Region' : t('full_region_btn')}
          </button>
        </div>

        <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', alignItems: 'center' }}>
          <button
            className={`btn btn-sm ${showFloodLayer ? 'btn-primary' : ''}`}
            onClick={() => setShowFloodLayer((v) => !v)}
          >
            <Layers size={13} /> {t('flood_zones_btn') === 'flood_zones_btn' ? 'Flood Zones' : t('flood_zones_btn')}
          </button>
          <button
            className={`btn btn-sm ${showAdminOffices ? 'btn-primary' : ''}`}
            onClick={() => setShowAdminOffices((v) => !v)}
          >
            <Building2 size={13} /> {t('admin_offices_btn') === 'admin_offices_btn' ? 'Admin Offices' : t('admin_offices_btn')}
          </button>
          <button
            className={`btn btn-sm ${showRoadsLayer ? 'btn-primary' : ''}`}
            onClick={() => setShowRoadsLayer((v) => !v)}
          >
            <RouteIcon size={13} /> {t('roads_btn') === 'roads_btn' ? 'Roads' : t('roads_btn')}
          </button>
          <button
            className={`btn btn-sm ${showLandslideLayer ? 'btn-primary' : ''}`}
            onClick={() => setShowLandslideLayer((v) => !v)}
          >
            <Mountain size={13} /> {t('landslides_btn') === 'landslides_btn' ? 'Landslides' : t('landslides_btn')}
          </button>
          <select
            className="pill-select"
            value={localMode}
            onChange={(e) => setLocalMode(e.target.value)}
            aria-label="Map Color Mode"
          >
            <option value="DEFAULT">Standard Map</option>
            <option value="FLOOD_EXPOSURE">Color by Flood Exposure</option>
            <option value="VULNERABILITY">Color by Vulnerability</option>
            <option value="SERVICE_GAP">Color by Service Gap</option>
          </select>
          <select
            className="pill-select"
            value={localBasemap}
            onChange={(e) => setLocalBasemap(e.target.value)}
            aria-label="Basemap Style"
          >
            <option value="OpenStreetMap">Street Map</option>
            <option value="Satellite (Esri)">Satellite</option>
            <option value="Terrain (OpenTopoMap)">Terrain</option>
          </select>
        </div>
      </div>

      <div
        ref={containerRef}
        style={{
          width: '100%',
          height: `${height}px`,
          borderRadius: '10px',
          border: '1px solid #e2e8f0',
          overflow: 'hidden',
        }}
      />

      <div className="map-legend">
        <div className="legend-group">
          <span className="legend-item"><span className="legend-dot" style={{ background: '#d97706' }} /> Selected Village</span>
          <span className="legend-item"><span className="legend-swatch" style={{ background: '#2563eb' }} /> Flood Zone</span>
          <span className="legend-item"><span className="legend-dot" style={{ background: '#b91c1c' }} /> Hospital</span>
          <span className="legend-item"><span className="legend-dot" style={{ background: '#6d28d9' }} /> Admin / Relief Office</span>
          {activeRoute && (
            <span className="legend-item"><span className="legend-swatch" style={{ background: '#047857' }} /> Safe Route</span>
          )}
          {localMode === 'VULNERABILITY' && (
            <>
              <span className="legend-item"><span className="legend-swatch" style={{ background: '#b91c1c' }} /> High Risk (≥50)</span>
              <span className="legend-item"><span className="legend-swatch" style={{ background: '#d97706' }} /> Moderate (30-50)</span>
              <span className="legend-item"><span className="legend-swatch" style={{ background: '#047857' }} /> Low (&lt;30)</span>
            </>
          )}
        </div>
        <span className="map-hint">Tip: Hover any village for risk metrics, or click it to switch location.</span>
      </div>
    </div>
  );
}
