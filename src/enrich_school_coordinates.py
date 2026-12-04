from pathlib import Path
import time

import pandas as pd
import requests


BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    BASE_DIR
    / "data"
    / "schools"
    / "three_district_emergency_school_facilities_master.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "data"
    / "schools"
    / "three_district_emergency_school_facilities_geocoded.csv"
)

GEOCODING_URL = "https://nominatim.openstreetmap.org/search"

HEADERS = {
    "User-Agent": "AI-Flood-Welfare-Academic-Project/1.0"
}


def geocode(query):
    try:
        response = requests.get(
            GEOCODING_URL,
            params={
                "q": query,
                "format": "json",
                "limit": 1,
                "countrycodes": "in",
            },
            headers=HEADERS,
            timeout=20,
        )

        response.raise_for_status()

        results = response.json()

        if not results:
            return None

        result = results[0]

        return {
            "latitude": float(result["lat"]),
            "longitude": float(result["lon"]),
            "display_name": result.get("display_name", ""),
        }

    except Exception as e:
        print(f"    Geocoding error: {e}")
        return None


def main():

    print("=" * 70)
    print("SCHOOL / RESIDENTIAL FACILITY COORDINATE ENRICHMENT")
    print("=" * 70)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found:\n{INPUT_FILE}"
        )

    df = pd.read_csv(
        INPUT_FILE,
        dtype=str
    ).fillna("")

    # Only process residential / Ashram candidates first.
    candidates = df[
        df["residential_candidate"]
        .astype(str)
        .str.upper()
        .eq("TRUE")
    ].copy()

    print(f"Total school records: {len(df)}")
    print(f"Residential/Ashram candidates: {len(candidates)}")

    # Add enrichment fields if they don't exist.
    for column in [
        "geocoding_source",
        "geocoding_display_name",
    ]:
        if column not in df.columns:
            df[column] = ""

    if "coordinate_status" not in df.columns:
        df["coordinate_status"] = ""

    found = 0
    not_found = 0

    for position, index in enumerate(candidates.index, start=1):

        row = df.loc[index]

        school_name = str(row["School Name"]).strip()
        district = str(row["district"]).strip()

        print()
        print(
            f"[{position}/{len(candidates)}] "
            f"{school_name} | {district}"
        )

        # Skip if already geocoded.
        if (
            str(row["latitude"]).strip()
            and str(row["longitude"]).strip()
            and str(row["coordinate_status"]).startswith("GEOCODED")
        ):
            print("    Already geocoded — skipping.")
            continue

        queries = [
            f"{school_name}, {district}, Maharashtra, India",
            f"{school_name}, {district}, Maharashtra",
        ]

        result = None

        for query in queries:

            print(f"    Searching: {query}")

            result = geocode(query)

            if result:
                break

            time.sleep(1.2)

        if result:

            df.at[index, "latitude"] = result["latitude"]
            df.at[index, "longitude"] = result["longitude"]

            df.at[index, "geocoding_source"] = (
                "OpenStreetMap Nominatim"
            )

            df.at[index, "geocoding_display_name"] = (
                result["display_name"]
            )

            df.at[index, "coordinate_status"] = (
                "GEOCODED_NEEDS_VERIFICATION"
            )

            found += 1

            print(
                f"    FOUND: "
                f"{result['latitude']}, "
                f"{result['longitude']}"
            )

        else:

            df.at[index, "coordinate_status"] = (
                "NOT_FOUND"
            )

            df.at[index, "geocoding_source"] = (
                "OpenStreetMap Nominatim"
            )

            not_found += 1

            print("    NOT FOUND")

        # Save progress after every record.
        df.to_csv(
            OUTPUT_FILE,
            index=False,
            encoding="utf-8-sig"
        )

        # Respect Nominatim request rate.
        time.sleep(1.2)

    print()
    print("=" * 70)
    print("GEOCODING COMPLETE")
    print("=" * 70)

    print(f"Total records: {len(df)}")
    print(f"Residential/Ashram candidates: {len(candidates)}")
    print(f"Coordinates found this run: {found}")
    print(f"Not found this run: {not_found}")

    print()
    print(f"Output:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    main()