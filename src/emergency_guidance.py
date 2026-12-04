"""
Emergency Guidance Module
-------------------------
Converts emergency decision-engine output into
clear citizen-facing emergency guidance.

Important:
- This is a decision-support layer.
- It does NOT provide official safety clearance.
- It uses the current GIS-based decision output.
"""


def generate_emergency_guidance(decision):
    """
    Generate citizen-facing emergency guidance
    from the emergency decision engine output.
    """

    route = decision.get("route", {})
    village = decision.get("village", {})
    facility = decision.get("facility", {})

    route_risk = route.get("route_risk", "UNKNOWN")

    guidance = {
    "emergency_status": route_risk,

    "location": {
        "village": village.get("village") or village.get("name"),
        "district": village.get("district"),
    },

    "recommended_facility": {
        "name": (
            facility.get("facility_name")
            or facility.get("name")
        ),
        "type": (
            facility.get("facility_type")
            or facility.get("type")
        ),
        "category": facility.get("category"),
    },

    "route": {
        "distance_km": (
            route.get("route_distance_km")
            or route.get("distance_km")
        ),

        "estimated_time_minutes": route.get(
            "estimated_time_minutes"
        ),

        "risk": route_risk,

        "flood_exposure_km": route.get(
            "flood_exposure_km"
        ),

        "river_exposure_km": route.get(
            "river_exposure_km"
        ),
    },

    "official_safety_clearance": False,

    "guidance": [],
}

    # ---------------------------------------------------------
    # Risk-specific guidance
    # ---------------------------------------------------------

    if route_risk == "HIGH":

        guidance["guidance"] = [
            "Do not rely on this route as a guaranteed safe route.",
            "Avoid flooded, submerged, or visibly unsafe roads.",
            "Follow instructions issued by local authorities.",
            "Use an officially designated evacuation facility if instructed.",
            "If the situation is immediately dangerous, contact emergency services.",
        ]

    elif route_risk == "MODERATE":

        guidance["guidance"] = [
            "Check current local flood and road conditions before travelling.",
            "Avoid flooded or visibly unsafe roads.",
            "Follow official emergency instructions.",
            "Reassess the route if rainfall, flooding, or road conditions change.",
            "Use an officially designated evacuation facility if instructed.",
        ]

    elif route_risk == "LOW":

        guidance["guidance"] = [
            "No elevated flood or river exposure was detected on the calculated route using the current GIS layers.",
            "Follow official emergency instructions.",
            "Avoid flooded or visibly unsafe roads.",
            "Reassess the route if current conditions change.",
        ]

    else:

        guidance["guidance"] = [
            "Route risk could not be determined.",
            "Do not rely on this result as a safety clearance.",
            "Check official emergency information before travelling.",
        ]

    return guidance


def print_emergency_guidance(guidance):
    """
    Print citizen-facing emergency guidance.
    """

    location = guidance["location"]
    facility = guidance["recommended_facility"]
    route = guidance["route"]

    print()
    print("=" * 70)
    print("CITIZEN EMERGENCY GUIDANCE")
    print("=" * 70)

    print()

    print("🚨 EMERGENCY STATUS")
    print(f"Risk Level: {guidance['emergency_status']}")

    print()

    print("📍 LOCATION")
    print(f"Village: {location['village']}")
    print(f"District: {location['district']}")

    print()

    print("🏥 RECOMMENDED EMERGENCY FACILITY")
    print(f"Name: {facility['name']}")
    print(f"Type: {facility['type']}")
    print(f"Category: {facility['category']}")

    print()

    print("🛣️ ROUTE")
    print(f"Distance: {route['distance_km']} km")
    print(
        f"Estimated Time: "
        f"{route['estimated_time_minutes']} minutes"
    )
    print(f"Route Risk: {route['risk']}")
    print(
        f"Flood Exposure: "
        f"{route['flood_exposure_km']} km"
    )
    print(
        f"River Exposure: "
        f"{route['river_exposure_km']} km"
    )

    print()

    print("📢 GUIDANCE")

    for index, message in enumerate(
        guidance["guidance"],
        start=1
    ):
        print(f"{index}. {message}")

    print()

    print("⚠️ SAFETY DISCLAIMER")
    print(
        "This is a GIS-based decision-support result "
        "and is NOT official safety clearance."
    )

    print("=" * 70)


# -------------------------------------------------------------
# TEST
# -------------------------------------------------------------

if __name__ == "__main__":

    from src.emergency_decision_engine import (
        generate_emergency_decision
    )

    decision = generate_emergency_decision(
        village_name="Chikhalgaon",
        district="Chandrapur",
        facility_name="Rural Hospital, Sindewahi"
    )

    guidance = generate_emergency_guidance(
        decision
    )

    print_emergency_guidance(
        guidance
    )