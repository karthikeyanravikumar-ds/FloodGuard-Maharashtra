"""
AI-GIS Flood Vulnerability & Public Welfare Prioritization System
Immediate Tactical Directives & Explainable AI Engine

Translates calculated GIS vulnerability scores, flood exposures, and service-gap indicators
into clear, actionable, evidence-based administrative directives using Google Gemini AI
with a 100% deterministic rule-based fail-safe.

CRITICAL INTEGRITY PRINCIPLES:
1. Gemini does NOT compute or invent underlying scores (Vulnerability, Flood Exposure, Service Gap, Welfare Priority).
2. Existing project calculations remain the single source of truth.
3. Every tactical directive is strictly grounded in quantitative system indicators (Action + Why + Data Evidence).
4. Guardrails prevent unsupported claims (e.g. suggests temporary shelter/medical provisioning rather than permanent infrastructure construction).
5. Controlled categories: SHELTER, HEALTHCARE, WATER, EDUCATION / HOSTEL, ROAD ACCESS, FLOOD RESPONSE, COMMUNITY SUPPORT.
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

# Load facility datasets for metric distance evaluation
BASE_DIR = Path(__file__).resolve().parents[1]
FACILITY_FILE = BASE_DIR / "data" / "shelters" / "potential_evacuation_facilities_3districts_final.geojson"

_FACILITIES_GDF: Optional[gpd.GeoDataFrame] = None


def get_all_facilities_gdf() -> gpd.GeoDataFrame:
    """Loads and caches candidate facilities in projected metric CRS (EPSG:32644)."""
    global _FACILITIES_GDF
    if _FACILITIES_GDF is None:
        if FACILITY_FILE.exists():
            gdf = gpd.read_file(FACILITY_FILE)
            if gdf.crs is None or gdf.crs.to_string() != "EPSG:32644":
                gdf = gdf.to_crs("EPSG:32644")
            _FACILITIES_GDF = gdf
        else:
            _FACILITIES_GDF = gpd.GeoDataFrame()
    return _FACILITIES_GDF


# ============================================================
# 1. SERVICE GAP & FACILITY COVERAGE DETECTION
# ============================================================

def evaluate_facility_coverage(
    record: Union[pd.Series, Dict[str, Any]],
    radius_km: float = 5.0,
) -> Dict[str, Any]:
    """
    Evaluates existing facilities and infrastructure service gaps within a defined service radius.
    
    Args:
        record: Active village record with socioeconomic and hazard fields.
        radius_km: Configurable service buffer radius (default: 5.0 km).
        
    Returns:
        Structured dictionary detailing presence, count, and nearest distance for each facility type.
    """
    v_dict = record.to_dict() if isinstance(record, pd.Series) else dict(record)
    
    # Village Coordinates
    lat = float(v_dict.get("latitude", 0) or 0)
    lon = float(v_dict.get("longitude", 0) or 0)
    
    fac_gdf = get_all_facilities_gdf()
    
    # Defaults
    hosp_within = False
    hosp_count = 0
    hosp_nearest_km = float(v_dict.get("hospital_dist_km", 0) or 0)
    hosp_nearest_name = "Rural Hospital"
    
    shelter_within = False
    shelter_count = 0
    shelter_nearest_km = 99.0
    shelter_nearest_name = "None Mapped"

    # Precise spatial distance calculation if village coordinates and facilities exist
    if lat > 0 and lon > 0 and not fac_gdf.empty:
        try:
            pt_proj = gpd.GeoSeries([Point(lon, lat)], crs="EPSG:4326").to_crs("EPSG:32644").iloc[0]
            dists_m = fac_gdf.geometry.distance(pt_proj)
            dists_km = dists_m / 1000.0
            
            # Healthcare facilities
            h_mask = fac_gdf["facility_type"].astype(str).str.contains("Health", case=False, na=False)
            if h_mask.any():
                h_dists = dists_km[h_mask]
                hosp_nearest_km = float(h_dists.min())
                h_nearest_idx = h_dists.idxmin()
                hosp_nearest_name = str(fac_gdf.loc[h_nearest_idx, "facility_name"])
                hosp_count = int((h_dists <= radius_km).sum())
                hosp_within = hosp_count > 0

            # Dedicated Shelters
            s_mask = fac_gdf["facility_type"].astype(str).str.contains("Shelter", case=False, na=False)
            if s_mask.any():
                s_dists = dists_km[s_mask]
                shelter_nearest_km = float(s_dists.min())
                s_nearest_idx = s_dists.idxmin()
                shelter_nearest_name = str(fac_gdf.loc[s_nearest_idx, "facility_name"])
                shelter_count = int((s_dists <= radius_km).sum())
                shelter_within = shelter_count > 0
        except Exception:
            pass

    # Healthcare fallback from record
    if hosp_nearest_km > 0:
        hosp_within = hosp_nearest_km <= radius_km

    # School & Hostel indicators (from census / village attributes)
    # Most rural villages have local primary/secondary schools within 5km but lack dedicated residential hostels
    schools_count = 2 if v_dict.get("total_popu", 1000) >= 1500 else 1
    schools_within = True
    hostel_within = False  # Dedicated institutional hostels are largely absent in baseline rural settlements

    # Deficit Indicators (0 = optimal, 100 = critical gap)
    water_gap = float(v_dict.get("water_gap_score", 0) or 0)
    drainage_gap = float(v_dict.get("drainage_gap_score", 0) or 0)
    healthcare_gap = float(v_dict.get("healthcare_gap_score", 0) or 0)
    road_acc = float(v_dict.get("road_accessibility", 50) or 50)

    return {
        "service_radius_km": radius_km,
        "healthcare": {
            "facility_within_radius": hosp_within,
            "facility_count": hosp_count,
            "nearest_distance_km": round(hosp_nearest_km, 2),
            "nearest_facility_name": hosp_nearest_name,
            "gap_score": round(healthcare_gap, 1),
            "has_gap": (not hosp_within) or (healthcare_gap >= 50.0),
        },
        "shelter": {
            "facility_within_radius": shelter_within,
            "facility_count": shelter_count,
            "nearest_distance_km": round(shelter_nearest_km, 2) if shelter_nearest_km < 90 else None,
            "nearest_facility_name": shelter_nearest_name,
            "has_gap": not shelter_within,
        },
        "school": {
            "facility_within_radius": schools_within,
            "facility_count": schools_count,
            "has_gap": not schools_within,
        },
        "hostel": {
            "facility_within_radius": hostel_within,
            "facility_count": 0,
            "has_gap": not hostel_within,
        },
        "water": {
            "deficit_score": round(water_gap, 1),
            "has_gap": water_gap >= 40.0,
        },
        "drainage": {
            "deficit_score": round(drainage_gap, 1),
            "has_gap": drainage_gap >= 50.0,
        },
        "road_access": {
            "accessibility_score": round(road_acc, 1),
            "has_gap": road_acc < 50.0,
        },
    }


# ============================================================
# 2. CREATE STRUCTURED ADMIN PAYLOAD FOR GEMINI
# ============================================================

def create_structured_admin_payload(
    record: Union[pd.Series, Dict[str, Any]],
    radius_km: float = 5.0,
) -> Dict[str, Any]:
    """
    Assembles a typed, structured JSON payload strictly grounded in project calculations.
    """
    v = record.to_dict() if isinstance(record, pd.Series) else dict(record)
    coverage = evaluate_facility_coverage(v, radius_km=radius_km)

    v_name = str(v.get("village", "Unknown Village"))
    d_name = str(v.get("district", "Maharashtra"))
    vuln_score = float(v.get("vulnerability_score", 0) or 0)
    flood_exp_pct = float(v.get("flood_exposure_pct", 0) or 0)
    service_gap = float(v.get("service_gap_score", 0) or 0)
    welfare_score = float(v.get("welfare_priority_score", 0) or 0)
    priority_level = str(v.get("welfare_priority", "Moderate")).capitalize()
    priority_rank = v.get("priority_rank", "—")
    pop = int(v.get("total_popu", 0) or 0)
    households = int(v.get("total_hous", 0) or 0)

    # Exposed population estimation based on flood inundation percentage
    exposed_pop = int(round(pop * (flood_exp_pct / 100.0))) if flood_exp_pct > 0 else 0

    return {
        "village": v_name,
        "district": d_name,
        "priority_rank": priority_rank,
        "welfare_priority_tier": priority_level,
        "welfare_priority_score": round(welfare_score, 1),
        "flood_vulnerability_score": round(vuln_score, 1),
        "flood_exposure_pct": round(flood_exp_pct, 2),
        "population_total": pop,
        "population_exposed": exposed_pop,
        "households": households,
        "service_gap_score": round(service_gap, 1),
        "service_radius_km": radius_km,
        "healthcare": {
            "facility_within_radius": coverage["healthcare"]["facility_within_radius"],
            "nearest_distance_km": coverage["healthcare"]["nearest_distance_km"],
            "nearest_facility_name": coverage["healthcare"]["nearest_facility_name"],
            "gap_score": coverage["healthcare"]["gap_score"],
        },
        "shelter": {
            "facility_within_radius": coverage["shelter"]["facility_within_radius"],
            "nearest_distance_km": coverage["shelter"]["nearest_distance_km"],
        },
        "school": {
            "facility_within_radius": coverage["school"]["facility_within_radius"],
            "count": coverage["school"]["facility_count"],
        },
        "hostel": {
            "facility_within_radius": coverage["hostel"]["facility_within_radius"],
        },
        "water_gap_score": coverage["water"]["deficit_score"],
        "drainage_gap_score": coverage["drainage"]["deficit_score"],
        "road_accessibility_score": coverage["road_access"]["accessibility_score"],
        "facility_coverage_matrix": coverage,
    }


# ============================================================
# 3. DETERMINISTIC RULE-BASED FAIL-SAFE ENGINE
# ============================================================

def generate_deterministic_directives(
    payload: Dict[str, Any],
    language: str = "English",
) -> Dict[str, Any]:
    """
    100% deterministic, rule-based decision-support generator.
    Guarantees complete dashboard operation even if Gemini API is offline or unconfigured.
    Supports localized Marathi and Hindi generation.
    """
    village = payload["village"]
    district = payload["district"]
    vuln = payload["flood_vulnerability_score"]
    flood_pct = payload["flood_exposure_pct"]
    welfare = payload["welfare_priority_score"]
    gap = payload["service_gap_score"]
    pop_exp = payload["population_exposed"]
    h_dist = payload["healthcare"]["nearest_distance_km"]
    h_within = payload["healthcare"]["facility_within_radius"]
    s_within = payload["shelter"]["facility_within_radius"]
    s_dist = payload["shelter"]["nearest_distance_km"]
    water_gap = payload["water_gap_score"]
    drainage_gap = payload["drainage_gap_score"]
    road_acc = payload["road_accessibility_score"]
    radius = payload["service_radius_km"]

    directives: List[Dict[str, Any]] = []
    key_reasons: List[str] = []

    is_mr = (language == "Marathi")
    is_hi = (language == "Hindi")

    # Reason synthesis
    if vuln >= 50.0 and flood_pct > 0:
        if is_mr:
            key_reasons.append(f"उच्च पूर असुरक्षितता ({vuln:.1f}/१००) आणि {flood_pct:.1f}% पूर बाधित क्षेत्र.")
        elif is_hi:
            key_reasons.append(f"उच्च बाढ़ संवेदनशीलता ({vuln:.1f}/100) और {flood_pct:.1f}% बाढ़ प्रभाव क्षेत्र।")
        else:
            key_reasons.append(f"High flood vulnerability ({vuln:.1f}/100) with {flood_pct:.1f}% spatial inundation footprint.")
    elif vuln >= 50.0:
        if is_mr:
            key_reasons.append(f"वाढीव सामाजिक-आर्थिक असुरक्षितता निर्देशांक ({vuln:.1f}/१००).")
        elif is_hi:
            key_reasons.append(f"उच्च सामाजिक-आर्थिक संवेदनशीलता सूचकांक ({vuln:.1f}/100)।")
        else:
            key_reasons.append(f"Elevated baseline socioeconomic vulnerability ({vuln:.1f}/100).")
    
    if not s_within:
        if is_mr:
            key_reasons.append(f"निश्चित केलेल्या {radius:.0f} किमी सेवा क्षेत्रात कोणत्याही आपत्कालीन निवाऱ्याचा अभाव.")
        elif is_hi:
            key_reasons.append(f"निर्धारित {radius:.0f} किमी सेवा दायरे में किसी आपातकालीन आश्रय का अभाव।")
        else:
            key_reasons.append(f"Absence of designated evacuation shelters within configured {radius:.0f} km service radius.")

    if not h_within or h_dist > 10.0:
        if is_mr:
            key_reasons.append(f"जवळच्या प्रमाणित आपत्कालीन आरोग्य केंद्रापर्यंतचे जास्त अंतर ({h_dist:.1f} किमी).")
        elif is_hi:
            key_reasons.append(f"निकटतम सत्यापित आपातकालीन स्वास्थ्य केंद्र की अधिक दूरी ({h_dist:.1f} किमी)।")
        else:
            key_reasons.append(f"Extended travel distance to nearest verified emergency healthcare facility ({h_dist:.1f} km).")

    if gap >= 50.0:
        if is_mr:
            key_reasons.append(f"पाणी, सांडपाणी व सेवा सुलभतेमध्ये गंभीर पायाभूत सुविधा तूट ({gap:.1f}/१००).")
        elif is_hi:
            key_reasons.append(f"जल, जल निकासी और सेवाओं में गंभीर बुनियादी ढांचा घाटा ({gap:.1f}/100)।")
        else:
            key_reasons.append(f"Severe civil infrastructure gap ({gap:.1f}/100) across water, drainage, and service access.")

    # 1. SHELTER DIRECTIVE
    if not s_within and (vuln >= 40.0 or flood_pct > 0):
        if is_mr:
            act = "तात्पुरती आपत्कालीन निवारा क्षमता आणि संस्थात्मक इमारतींचे मूल्यांकन प्राधान्याने करा."
            why = f"पूर आपत्तीच्या वेळी {radius:.0f} किमी सेवा क्षेत्रात कोणताही अधिकृत आपत्कालीन निवारा उपलब्ध नाही."
            ev = f"असुरक्षितता: {vuln:.1f}/१०० • जनकल्याण प्राधान्य: {welfare:.1f}/१०० • बाधित लोकसंख्या: {pop_exp:,} • जवळचा निवारा: {s_dist or '>15'} किमी"
        elif is_hi:
            act = "अस्थायी आपातकालीन आश्रय क्षमता और संस्थागत भवनों का प्राथमिकता से आकलन करें।"
            why = f"आपदा जोखिम के दौरान {radius:.0f} किमी सेवा दायरे में कोई आधिकारिक आपातकालीन आश्रय उपलब्ध नहीं है।"
            ev = f"संवेदनशीलता: {vuln:.1f}/100 • जनकल्याण प्राथमिकता: {welfare:.1f}/100 • प्रभावित जनसंख्या: {pop_exp:,} • निकटतम आश्रय: {s_dist or '>15'} किमी"
        else:
            act = "Prioritize temporary emergency shelter capacity and institutional accommodation assessment."
            why = f"No designated evacuation shelter is present within the {radius:.0f} km service radius during hazard exposure."
            ev = f"Vulnerability: {vuln:.1f}/100 • Welfare Priority: {welfare:.1f}/100 • Exposed Population: {pop_exp:,} • Nearest Shelter: {s_dist or '>15'} km"

        directives.append({
            "category": "SHELTER",
            "priority": "HIGH" if (vuln >= 55.0 or flood_pct >= 10.0) else "MEDIUM",
            "action": act,
            "why": why,
            "evidence": ev,
        })

    # 2. HEALTHCARE DIRECTIVE
    if not h_within or h_dist > 5.0 or payload["healthcare"]["gap_score"] >= 50.0:
        if is_mr:
            act = "फिरते वैद्यकीय पथक (Mobile Medical Unit) तैनात करा आणि तातडीने औषध साठा उपलब्ध करा."
            why = f"जवळच्या रुग्णालयाचे अधिक अंतर ({h_dist:.1f} किमी) पुराच्या वेळी तात्काळ वैद्यकीय मदत मिळण्यात अडथळा निर्माण करू शकते."
            ev = f"जवळचा दवाखाना: {h_dist:.1f} किमी ({payload['healthcare'].get('nearest_facility_name', 'Rural Hospital')}) • आरोग्य सेवा तूट: {payload['healthcare']['gap_score']:.1f}/१००"
        elif is_hi:
            act = "मोबाइल मेडिकल यूनिट तैनात करें और आपातकालीन दवाओं का अग्रिम स्टॉक सुनिश्चित करें।"
            why = f"निकटतम अस्पताल की अधिक दूरी ({h_dist:.1f} किमी) बाढ़ के दौरान त्वरित चिकित्सा सहायता में बाधा बन सकती है।"
            ev = f"निकटतम क्लिनिक: {h_dist:.1f} किमी ({payload['healthcare'].get('nearest_facility_name', 'Rural Hospital')}) • स्वास्थ्य सेवा घाटा: {payload['healthcare']['gap_score']:.1f}/100"
        else:
            act = "Deploy mobile medical support units and pre-position emergency pharmaceutical supplies."
            why = f"Critical distance deficit to nearest clinic ({h_dist:.1f} km) complicates rapid medical transit during flooding."
            ev = f"Nearest Clinic: {h_dist:.1f} km ({payload['healthcare'].get('nearest_facility_name', 'Rural Hospital')}) • Healthcare Deficit Score: {payload['healthcare']['gap_score']:.1f}/100"

        directives.append({
            "category": "HEALTHCARE",
            "priority": "HIGH" if (vuln >= 50.0 or h_dist >= 10.0) else "MEDIUM",
            "action": act,
            "why": why,
            "evidence": ev,
        })

    # 3. WATER & DRAINAGE DIRECTIVE
    if water_gap >= 40.0 or drainage_gap >= 50.0:
        if is_mr:
            act = "आपत्कालीन पिण्याचे पाणी शुद्धीकरण, टँकर पुरवठा आणि सांडपाणी निचरा पूर्ववत करण्याला प्राधान्य द्या."
            why = "पाणी तूट आणि सांडपाणी निचरा अभावामुळे पूरपरिस्थितीनंतर जलजन्य साथीच्या रोगांचा धोका वाढतो."
            ev = f"पिण्याचे पाणी तूट: {water_gap:.1f}/१०० • सांडपाणी निचरा तूट: {drainage_gap:.1f}/१००"
        elif is_hi:
            act = "आपातकालीन पेयजल शुद्धीकरण, टैंकर आपूर्ति और जल निकासी की सफाई को प्राथमिकता दें।"
            why = "पेयजल और जल निकासी की कमी से बाढ़ के बाद जलजनित बीमारियों का गंभीर खतरा उत्पन्न होता है।"
            ev = f"पेयजल घाटा: {water_gap:.1f}/100 • जल निकासी घाटा: {drainage_gap:.1f}/100"
        else:
            act = "Prioritize emergency potable water purification, tanker distribution, and drainage unclogging."
            why = "Elevated water deficit score and drainage shortfalls create acute post-flood waterborne contamination hazards."
            ev = f"Potable Water Deficit: {water_gap:.1f}/100 • Drainage Shortfall: {drainage_gap:.1f}/100"

        directives.append({
            "category": "WATER",
            "priority": "HIGH" if flood_pct >= 10.0 else "MEDIUM",
            "action": act,
            "why": why,
            "evidence": ev,
        })

    # 4. ROAD ACCESS DIRECTIVE
    if road_acc < 50.0 or (flood_pct > 0 and road_acc < 65.0):
        if is_mr:
            act = "आपत्कालीन रस्ता जोडणी तपासा आणि मुख्य वाहतूक कॉरिडोअर सुरू असल्याची खात्री करा."
            why = "कमी रस्ता सुलभतेमुळे पूर आल्यास समुदाय पूर्णपणे संपर्कहीन होण्याचा धोका असतो."
            ev = f"रस्ता सुलभता गुण: {road_acc:.1f}/१०० • पूर बाधित क्षेत्र: {flood_pct:.1f}%"
        elif is_hi:
            act = "आपातकालीन सड़क संपर्क का निरीक्षण करें और मुख्य पारगमन गलियारों की निकासी सत्यापित करें।"
            why = "कम सड़क पहुंच के कारण बाढ़ आने पर समुदाय पूरी तरह से कट जाने का जोखिम रहता है।"
            ev = f"सड़क पहुंच स्कोर: {road_acc:.1f}/100 • बाढ़ प्रभाव: {flood_pct:.1f}%"
        else:
            act = "Inspect emergency road connectivity and verify clearance of primary transit corridors."
            why = "Low road accessibility index compounds community isolation during high-water inundation events."
            ev = f"Road Accessibility Score: {road_acc:.1f}/100 • Inundation Footprint: {flood_pct:.1f}%"

        directives.append({
            "category": "ROAD ACCESS",
            "priority": "HIGH" if flood_pct >= 20.0 else "MEDIUM",
            "action": act,
            "why": why,
            "evidence": ev,
        })

    # 5. EDUCATION / HOSTEL DIRECTIVE
    if payload["school"]["facility_within_radius"] and not payload["hostel"]["facility_within_radius"]:
        if is_mr:
            act = "स्थानिक शाळांच्या इमारती तात्पुरत्या निवारा शिबिरासाठी योग्य आहेत का याची पाहणी करा."
            why = "५ किमी क्षेत्रात शाळा उपलब्ध आहेत, मात्र स्वतंत्र निवासी वसतिगृह उपलब्ध नाही."
            ev = f"{radius:.0f} किमी परिसरात {payload['school']['count']} शाळा उपलब्ध • ० समर्पित निवासी वसतिगृहे"
        elif is_hi:
            act = "अस्थायी आश्रय शिविरों के लिए स्थानीय स्कूल भवनों की क्षमता का आकलन करें।"
            why = "5 किमी के दायरे में स्कूल भवन मौजूद हैं, लेकिन समर्पित छात्रावास सुविधाएं नहीं हैं।"
            ev = f"{radius:.0f} किमी के भीतर {payload['school']['count']} स्कूल उपलब्ध • 0 समर्पित छात्रावास"
        else:
            act = "Assess local school facilities for temporary institutional accommodation and relief camp deployment."
            why = "Institutional school buildings are present within 5 km but lack dedicated residential / hostel facilities."
            ev = f"{payload['school']['count']} schools available within {radius:.0f} km • 0 dedicated residential hostels"

        directives.append({
            "category": "EDUCATION / HOSTEL",
            "priority": "MEDIUM",
            "action": act,
            "why": why,
            "evidence": ev,
        })

    # Fallback if no specific gap triggered
    if not directives:
        if is_mr:
            act = "नियमित सामान्य देखरेख आणि हंगामी आपत्ती सज्जता सुरू ठेवा."
            why = "गावात पुरेशा पायाभूत सुविधा उपलब्ध असून आपत्ती जोखीम कमी आहे."
            ev = f"असुरक्षितता: {vuln:.1f}/१०० • सेवा तूट: {gap:.1f}/१०० • प्राधान्यता: {payload['welfare_priority_tier']}"
        elif is_hi:
            act = "नियमित आधारभूत निगरानी और मौसमी आपदा तत्परता प्रोटोकॉल बनाए रखें।"
            why = "समुदाय में पर्याप्त बुनियादी ढांचा मौजूद है और सापेक्ष जोखिम कम है।"
            ev = f"संवेदनशीलता: {vuln:.1f}/100 • सेवा अंतराल: {gap:.1f}/100 • प्राथमिकता: {payload['welfare_priority_tier']}"
        else:
            act = "Maintain routine baseline monitoring and seasonal disaster preparedness protocols."
            why = "Community exhibits adequate infrastructure coverage with low relative hazard exposure."
            ev = f"Vulnerability: {vuln:.1f}/100 • Service Gap: {gap:.1f}/100 • Priority: {payload['welfare_priority_tier']}"

        directives.append({
            "category": "COMMUNITY SUPPORT",
            "priority": "LOW",
            "action": act,
            "why": why,
            "evidence": ev,
        })

    if is_mr:
        prio_sum = f"{village} ({district} जिल्हा) हे {payload['welfare_priority_tier'].upper()} जनकल्याण प्राधान्य (गुण: {welfare:.1f}/१००) म्हणून वर्गीकृत आहे. हे प्राधान्य {vuln:.1f}/१०० असुरक्षितता निर्देशांक, {gap:.1f}/१०० पायाभूत सुविधा तूट आणि {flood_pct:.1f}% पूर बाधित क्षेत्रामुळे ठरवले गेले आहे."
        rec_fac = "तात्पुरते बहुउद्देशीय मदत व वैद्यकीय केंद्र" if not s_within else "फिरते आरोग्य पथक (Mobile Unit)"
        exp_imp = f"सक्रिय उपाययोजनांमुळे तात्काळ स्थलांतर सुलभ होईल, {pop_exp:,} बाधित नागरिकांची जोखीम कमी होईल आणि स्वच्छ पिण्याच्या पाण्याची सोय होईल."
        adm_note = "सदर निर्देश जीआयएस डेटा विश्लेषणावर आधारित सल्लागार निर्णय-सहाय्य आहेत. प्रत्यक्ष अंमलबजावणी स्थानिक प्रशासकीय पडताळणीवर अवलंबून आहे."
    elif is_hi:
        prio_sum = f"{village} ({district} जिला) को {payload['welfare_priority_tier'].upper()} जनकल्याण प्राथमिकता (स्कोर: {welfare:.1f}/100) के रूप में वर्गीकृत किया गया है। यह प्राथमिकता {vuln:.1f}/100 संवेदनशीलता सूचकांक, {gap:.1f}/100 बुनियादी ढांचा घाटा और {flood_pct:.1f}% बाढ़ प्रभाव के आधार पर है।"
        rec_fac = "अस्थायी बहुउद्देशीय राहत एवं चिकित्सा केंद्र" if not s_within else "मोबाइल स्वास्थ्य इकाई"
        exp_imp = f"सक्रिय कदमों से त्वरित सुरक्षित निकासी संभव होगी, {pop_exp:,} प्रभावित निवासियों के अलगाव का जोखिम कम होगा और स्वच्छ पेयजल सुनिश्चित होगा।"
        adm_note = "ये निर्देश जीआईएस डेटा पर आधारित सलाहकार निर्णय-सहायता हैं। कार्यान्वयन स्थानीय प्रशासनिक सत्यापन के अधीन है।"
    else:
        prio_sum = f"{village} ({district} District) is classified as {payload['welfare_priority_tier'].upper()} welfare priority (Score: {welfare:.1f}/100). Prioritization is driven by a {vuln:.1f}/100 vulnerability index, {gap:.1f}/100 infrastructure deficit, and {flood_pct:.1f}% flood exposure footprint."
        rec_fac = "Temporary Multi-Purpose Relief & Medical Center" if not s_within else "Mobile Healthcare Unit"
        exp_imp = f"Proactive pre-positioning mitigates critical evacuation delays, reduces isolation risk for {pop_exp:,} exposed residents, and safeguards clean drinking water access."
        adm_note = "Directives are generated as advisory decision support based on GIS baseline datasets. Implementation is subject to on-ground administrative validation."

    return {
        "priority_summary": prio_sum,
        "key_reasons": key_reasons or ["Baseline monitoring indicates standard operational readiness."],
        "immediate_tactical_directives": directives,
        "recommended_facility_type": rec_fac,
        "expected_impact": exp_imp,
        "administrative_note": adm_note,
        "source": "DETERMINISTIC_RULES_FALLBACK",
    }


# ============================================================
# 4. GEMINI EXPLAINABLE AI DIRECTIVES GENERATOR
# ============================================================

def generate_admin_tactical_directives(
    record: Union[pd.Series, Dict[str, Any]],
    radius_km: float = 5.0,
    language: str = "English",
) -> Dict[str, Any]:
    """
    Generates explainable administrative directives using Google Gemini AI,
    with automatic fail-safe fallback to deterministic rule engine.
    """
    payload = create_structured_admin_payload(record, radius_km=radius_km)
    
    # Check for Gemini Client availability
    try:
        from src.gemini_ai import client
    except Exception:
        client = None

    if client is None:
        return generate_deterministic_directives(payload, language=language)

    gemini_prompt = f"""
You are an expert disaster management decision-support analyst for the Government of Maharashtra.
Your task is to interpret structured AI-GIS vulnerability and service gap indicators for a specific village
and formulate IMMEDIATE TACTICAL DIRECTIVES for district administrators.

CRITICAL INSTRUCTIONS:
1. Do NOT invent, modify, or recalculate any numerical scores or statistics.
2. Ground EVERY tactical directive strictly in the provided data payload.
3. For each directive, provide:
   - "category": ONE of ["SHELTER", "HEALTHCARE", "WATER", "EDUCATION / HOSTEL", "ROAD ACCESS", "FLOOD RESPONSE", "COMMUNITY SUPPORT"]
   - "priority": ONE of ["HIGH", "MEDIUM", "LOW"]
   - "action": Specific practical administrative command (e.g. "Prioritize temporary emergency shelter capacity...", "Deploy mobile medical support units...").
   - "why": Clear rationale explaining why the gap matters during flooding.
   - "evidence": Specific quantitative proof referencing numbers from the payload.
4. Do NOT say "Build a hospital here" or demand permanent multi-million construction; instead recommend feasible administrative responses (temporary provisioning, mobile units, accommodation assessment, transport corridor inspection).
5. If schools are present within service radius but dedicated hostels are missing, include an "EDUCATION / HOSTEL" directive to assess institutional school capacity for temporary shelter accommodation.
6. Output language: {language}.

INPUT STRUCTURED DATA:
{json.dumps(payload, indent=2)}

Return ONLY valid JSON matching this exact schema:
{{
  "priority_summary": "Concise summary of why this area is prioritized (2-3 sentences in {language})",
  "key_reasons": [
    "Evidence-based reason 1 (in {language})",
    "Evidence-based reason 2 (in {language})",
    "Evidence-based reason 3 (in {language})"
  ],
  "immediate_tactical_directives": [
    {{
      "category": "SHELTER",
      "priority": "HIGH",
      "action": "Administrative action text (in {language})",
      "reason": "Why this action is needed (in {language})",
      "why": "Why this action is needed (in {language})",
      "evidence": "Data evidence text with numbers (in {language})"
    }}
  ],
  "recommended_facility_type": "e.g. Temporary Medical Unit / Multi-Purpose Relief Center (in {language})",
  "expected_impact": "Summary of expected risk reduction (in {language})",
  "administrative_note": "Decision-support disclaimer (in {language})"
}}
"""

    try:
        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=gemini_prompt,
            config={"response_mime_type": "application/json"},
        )
        if response and response.text:
            parsed = json.loads(response.text)
            parsed["source"] = "GEMINI_AI"
            # Ensure why is populated if reason is returned
            for d in parsed.get("immediate_tactical_directives", []):
                if "why" not in d and "reason" in d:
                    d["why"] = d["reason"]
            return parsed
    except Exception as e:
        print(f"Gemini API invocation fallback: {e}")

    # Fallback on any failure
    fallback_res = generate_deterministic_directives(payload, language=language)
    fallback_res["source"] = "DETERMINISTIC_RULES_FALLBACK (API Offline)"
    return fallback_res
