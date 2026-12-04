from pathlib import Path
import re

path = Path("app.py")
text = path.read_text(encoding="utf-8-sig")

# ============================================================
# 1. FIX EMERGENCY DATA VARIABLE
# ============================================================

text = text.replace(
    'location = emergency_data.get("location", {}) or {}\n'
    '        alert = emergency_data.get("alert", {}) or {}',
    'location = emergency_data.get("location", {}) or {}\n'
    '        vulnerability = emergency_data.get("vulnerability", {}) or {}\n'
    '        alert = emergency_data.get("alert", {}) or {}'
)

# ============================================================
# 2. FIX VULNERABILITY / FLOOD / WELFARE METRICS
# ============================================================

pattern = re.compile(
    r'with c2:\s+'
    r'vulnerability = location\.get\("vulnerability"\).*?'
    r'with c4:\s+'
    r'st\.metric\(\s*"Welfare Priority",\s*'
    r'location\.get\("welfare_priority", "—"\),\s*\)',
    re.S
)

replacement = '''with c2:
            vulnerability_score = vulnerability.get("score")

            st.metric(
                "Vulnerability",
                (
                    f"{float(vulnerability_score):.2f}"
                    if vulnerability_score is not None
                    else "—"
                ),
            )

        with c3:
            flood_exposure = vulnerability.get("flood_exposure_pct")

            st.metric(
                "Flood Exposure",
                (
                    f"{float(flood_exposure):.2f}%"
                    if flood_exposure is not None
                    else "—"
                ),
            )

        with c4:
            st.metric(
                "Welfare Priority",
                vulnerability.get("welfare_priority", "—"),
            )'''

text, count = pattern.subn(replacement, text, count=1)

print("Metric block replacements:", count)

# ============================================================
# 3. FIX OPENSTREETMAP BASEMAP
# ============================================================

text = text.replace(
    'tiles="CartoDB positron"',
    'tiles="OpenStreetMap"'
)

text = text.replace(
    'tiles="CartoDB Positron"',
    'tiles="OpenStreetMap"'
)

# ============================================================
# 4. WEATHER DATA — SUPPORT BOTH DATA FORMATS
# ============================================================

old_weather = '''temp = weather.get("temperature")
                    st.metric(
                        "Temperature",
                        f"{float(temp):.1f} °C" if temp is not None else "—",
                    )

                with w2:
                    humidity = weather.get("humidity")
                    st.metric(
                        "Humidity",
                        f"{int(humidity)}%" if humidity is not None else "—",
                    )'''

new_weather = '''temp = (
                        weather.get("temperature")
                        if weather.get("temperature") is not None
                        else weather.get("temperature_c")
                    )

                    st.metric(
                        "Temperature",
                        f"{float(temp):.1f} °C"
                        if temp is not None
                        else "—",
                    )

                with w2:
                    humidity = (
                        weather.get("humidity")
                        if weather.get("humidity") is not None
                        else weather.get("humidity_pct")
                    )

                    st.metric(
                        "Humidity",
                        f"{float(humidity):.0f}%"
                        if humidity is not None
                        else "—",
                    )'''

if old_weather in text:
    text = text.replace(old_weather, new_weather, 1)
    print("Weather block fixed.")
else:
    print("Weather block already changed or pattern not found.")

# ============================================================
# 5. ROUTE DATA — SUPPORT ALL CURRENT KEY NAMES
# ============================================================

old_route = '''distance = route.get("distance_km")
            if distance is None:
                distance = route.get("route_distance_km")

            eta = route.get("estimated_time_min")
            if eta is None:
                eta = route.get("estimated_time_minutes")

            route_risk = (
                route.get("risk")
                or route.get("route_risk")
                or "UNKNOWN"
            )'''

new_route = '''distance = (
                route.get("distance_km")
                or route.get("route_distance_km")
            )

            eta = (
                route.get("estimated_time_min")
                or route.get("estimated_time_minutes")
            )

            route_risk = (
                route.get("risk")
                or route.get("route_risk")
                or route.get("risk_level")
                or "UNKNOWN"
            )'''

if old_route in text:
    text = text.replace(old_route, new_route, 1)
    print("Route block fixed.")

# ============================================================
# 6. SHOW ACTUAL ROUTE ERROR INSTEAD OF UNKNOWN
# ============================================================

old_caption = '''st.caption(
                f"Flood exposure: "
                f"{float(flood_route_exposure):.2f} km"
                if flood_route_exposure is not None
                else "Flood exposure: unavailable"
            )'''

new_caption = '''st.caption(
                f"Flood exposure: "
                f"{float(flood_route_exposure):.2f} km"
                if flood_route_exposure is not None
                else "Flood exposure: unavailable"
            )

            if route.get("error"):
                st.warning(
                    f"Route engine message: {route.get('error')}"
                )'''

if old_caption in text:
    text = text.replace(old_caption, new_caption, 1)

# ============================================================
# 7. EMERGENCY MAP — OPENSTREETMAP
# ============================================================

text = text.replace(
    'tiles="CartoDB positron",',
    'tiles="OpenStreetMap",'
)

# ============================================================
# 8. FIX COMMON UTF-8 MOJIBAKE
# ============================================================

mojibake = {
    "ðŸš¨": "🚨",
    "ðŸŒ¦ï¸": "🌦️",
    "ðŸ—ºï¸": "🗺️",
    "ðŸ“¢": "📢",
    "ðŸ¥": "🏥",
    "ðŸ›£ï¸": "🛣️",
    "ðŸ“": "📍",
    "ðŸŸ¢": "🟢",
    "ðŸŸ¡": "🟡",
    "ðŸŸ ": "🟠",
    "ðŸ”´": "🔴",
    "â€”": "—",
    "â€¢": "•",
    "â‚¬": "€",
}

for bad, good in mojibake.items():
    text = text.replace(bad, good)

# ============================================================
# SAVE
# ============================================================

path.write_text(text, encoding="utf-8")

print()
print("========================================")
print(" EMERGENCY DASHBOARD REPAIR COMPLETE")
print("========================================")
print()
