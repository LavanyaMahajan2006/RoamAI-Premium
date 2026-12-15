"""
RoamAI - Worldwide Attraction Scraper

Collects tourist attractions using OpenStreetMap.
Includes multiple Overpass servers, retries and error handling.
"""

import math
import time
import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

# Multiple Overpass servers for reliability
OVERPASS_SERVERS = [
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.nchc.org.tw/api/interpreter"
]

HEADERS = {
    "User-Agent": "RoamAITravelPlanner/1.0 (travel research application)",
    "Accept": "application/json"
}

MAX_RETRIES = 1


def _calculate_distance(lat1, lon1, lat2, lon2):
    """Calculate distance in km using Haversine formula."""
    earth_radius = 6371
    lat1, lon1, lat2, lon2 = map(math.radians, [float(lat1), float(lon1), float(lat2), float(lon2)])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return round(earth_radius * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def get_city_coordinates(city):
    """Find the coordinates of a city using Open-Meteo geocoding with Nominatim fallback."""

    try:
        response = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "en", "format": "json"},
            timeout=8
        )
        response.raise_for_status()
        results = response.json().get("results", [])
        if results:
            return {
                "latitude": float(results[0]["latitude"]),
                "longitude": float(results[0]["longitude"])
            }
    except (requests.RequestException, ValueError, KeyError, TypeError):
        pass

    params = {
        "q": city,
        "format": "json",
        "limit": 1
    }

    try:
        response = requests.get(
            NOMINATIM_URL,
            params=params,
            headers=HEADERS,
            timeout=10
        )

        response.raise_for_status()
        results = response.json()

        if not results:
            print(f"No location found for: {city}")
            return None

        return {
            "latitude": float(results[0]["lat"]),
            "longitude": float(results[0]["lon"])
        }

    except (requests.RequestException, ValueError, KeyError) as error:
        print(f"Location search error: {error}")
        return None


def build_attraction_query(latitude, longitude, radius):
    """Build the Overpass query for attractions."""

    return f"""
    [out:json][timeout:12];
    (
      node["tourism"~"attraction|museum|viewpoint|zoo|theme_park"]
        (around:{radius},{latitude},{longitude});

      way["tourism"~"attraction|museum|viewpoint|zoo|theme_park"]
        (around:{radius},{latitude},{longitude});

      node["historic"]
        (around:{radius},{latitude},{longitude});

      way["historic"]
        (around:{radius},{latitude},{longitude});

      node["leisure"="park"]
        (around:{radius},{latitude},{longitude});

      way["leisure"="park"]
        (around:{radius},{latitude},{longitude});
    );
    out center tags 150;
    """


def fetch_overpass_data(query):
    """
    Try multiple Overpass servers.
    Automatically switches servers when one fails.
    """

    for server in OVERPASS_SERVERS:

        for attempt in range(MAX_RETRIES):

            try:
                print(
                    f"Trying attraction server: {server} "
                    f"(attempt {attempt + 1})"
                )

                response = requests.post(
                    server,
                    data={"data": query},
                    headers=HEADERS,
                    timeout=15
                )

                response.raise_for_status()

                # Validate JSON response
                try:
                    data = response.json()
                except ValueError:
                    raise ValueError("Server returned invalid JSON")

                if not isinstance(data, dict):
                    raise ValueError("Unexpected response format")

                if "elements" not in data:
                    raise ValueError("Missing elements in response")

                print(f"Attraction data received from: {server}")
                return data

            except (
                requests.RequestException,
                ValueError
            ) as error:

                print(
                    f"Overpass server failed: {server} - {error}"
                )

                # Wait before retrying
                if attempt < MAX_RETRIES - 1:
                    time.sleep(2 + attempt * 3)

        print(f"Switching to next Overpass server...")

    print("All Overpass servers failed.")
    return None


def remove_duplicate_attractions(attractions):
    """Remove duplicate attraction entries."""

    unique_attractions = []
    seen = set()

    for attraction in attractions:

        key = (
            attraction["name"].strip().lower(),
            round(float(attraction["latitude"]), 6),
            round(float(attraction["longitude"]), 6)
        )

        if key not in seen:
            seen.add(key)
            unique_attractions.append(attraction)

    return unique_attractions


def search_nominatim_attractions(city, center_lat=None, center_lon=None, limit=25):
    """Fallback attraction search via Nominatim when Overpass is busy."""
    queries = [f"tourist attraction in {city}", f"museum in {city}", f"park in {city}"]
    found = []
    seen = set()

    for query in queries:
        try:
            response = requests.get(
                NOMINATIM_URL,
                params={
                    "q": query,
                    "format": "json",
                    "addressdetails": 1,
                    "namedetails": 1,
                    "limit": 10
                },
                headers=HEADERS,
                timeout=8
            )
            response.raise_for_status()
            results = response.json()
        except (requests.RequestException, ValueError):
            continue

        for result in results:
            name = (
                result.get("namedetails", {}).get("name:en")
                or result.get("namedetails", {}).get("name")
                or result.get("name")
                or ""
            ).strip()
            if not name or name.lower() in seen:
                continue
            seen.add(name.lower())

            try:
                lat = float(result["lat"])
                lon = float(result["lon"])
            except (KeyError, TypeError, ValueError):
                continue

            dist = (
                _calculate_distance(center_lat, center_lon, lat, lon)
                if center_lat is not None and center_lon is not None
                else None
            )

            found.append({
                "name": name,
                "category": result.get("type", "attraction"),
                "city": city,
                "latitude": lat,
                "longitude": lon,
                "distance_km": dist,
                "address": result.get("display_name", city),
                "description": "",
                "website": "",
                "opening_hours": "Not available",
                "entry_fee": None,
                "rating": None,
                "source": "OpenStreetMap place search"
            })
            if len(found) >= limit:
                return found

    return found


_NON_TOURIST_KEYWORDS = (
    "university", "college", "school", "institute", "academy",
    "hospital", "clinic", "medical", "pharmacy",
    "airport", "air force", "army", "cantonment", "barracks",
    "railway station", "junction", "bus stand", "metro station",
    "constituency", "tehsil", "taluka", "district", "municipality",
    "police", "court", "jail", "prison", "bank", "atm", "post office",
)


def _is_tourist_place_name(name):
    lower = str(name or "").strip().lower()
    if not lower:
        return False
    return not any(kw in lower for kw in _NON_TOURIST_KEYWORDS)


def search_wikipedia_attractions(city, center_lat, center_lon, limit=25):
    """Wikipedia landmark search + filtered geosearch fallback for real tourist attractions."""
    city_lower = city.strip().lower()
    results = []
    seen = set()

    # 1. Targeted Wikipedia search for tourist landmarks in the city
    try:
        search_resp = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": f"{city} fort OR palace OR temple OR museum OR garden OR lake OR monument",
                "gsrlimit": min(limit, 25),
                "prop": "coordinates|extracts",
                "exintro": True,
                "explaintext": True,
                "exsentences": 2,
                "format": "json"
            },
            headers={"User-Agent": HEADERS["User-Agent"]},
            timeout=8
        )
        search_resp.raise_for_status()
        pages = (search_resp.json().get("query") or {}).get("pages") or {}
        for page in pages.values():
            title = str(page.get("title") or "").strip()
            if not title or title.lower() == city_lower or not _is_tourist_place_name(title):
                continue
            coords = page.get("coordinates") or []
            if not coords:
                continue
            lat = coords[0].get("lat")
            lon = coords[0].get("lon")
            if lat is None or lon is None:
                continue
            dist = (
                _calculate_distance(center_lat, center_lon, lat, lon)
                if center_lat is not None and center_lon is not None
                else None
            )
            if dist is not None and dist > 35:
                continue
            if title.lower() in seen:
                continue
            seen.add(title.lower())
            results.append({
                "name": title,
                "category": "attraction",
                "city": city,
                "latitude": float(lat),
                "longitude": float(lon),
                "distance_km": dist,
                "address": city,
                "description": str(page.get("extract") or "").strip(),
                "website": "",
                "opening_hours": "",
                "entry_fee": None,
                "rating": None,
                "source": "Wikipedia Landmarks"
            })
    except (requests.RequestException, ValueError):
        pass

    if len(results) >= 6 or center_lat is None or center_lon is None:
        return results[:limit]

    # 2. Filtered Wikipedia geosearch to top up if needed
    try:
        response = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "geosearch",
                "gscoord": f"{center_lat}|{center_lon}",
                "gsradius": 10000,
                "gslimit": 30,
                "format": "json"
            },
            headers={"User-Agent": HEADERS["User-Agent"]},
            timeout=8
        )
        response.raise_for_status()
        items = response.json().get("query", {}).get("geosearch", [])
        for item in items:
            title = str(item.get("title") or "").strip()
            if (
                not title
                or title.lower() == city_lower
                or title.lower() in seen
                or not _is_tourist_place_name(title)
            ):
                continue
            lat = item.get("lat")
            lon = item.get("lon")
            if lat is None or lon is None:
                continue
            seen.add(title.lower())
            results.append({
                "name": title,
                "category": "attraction",
                "city": city,
                "latitude": float(lat),
                "longitude": float(lon),
                "distance_km": round(float(item.get("dist", 0)) / 1000.0, 2),
                "address": city,
                "description": "",
                "website": "",
                "opening_hours": "",
                "entry_fee": None,
                "rating": None,
                "source": "Wikipedia Geosearch"
            })
            if len(results) >= limit:
                break
    except (requests.RequestException, ValueError):
        pass

    return results[:limit]


def search_attractions(city, radius=10000, limit=100, lat=None, lon=None):
    """
    Search for tourist attractions around a city.

    Returns a list of attraction dictionaries.
    """

    if not city or not city.strip():
        print("Please provide a valid city name.")
        return []

    if lat is None or lon is None:
        location = get_city_coordinates(city.strip())

        if not location:
            return search_nominatim_attractions(city.strip(), limit=min(limit, 25))

        latitude = location["latitude"]
        longitude = location["longitude"]
    else:
        latitude = float(lat)
        longitude = float(lon)

    query = build_attraction_query(
        latitude,
        longitude,
        radius
    )

    # Fetch data using multiple Overpass servers
    data = fetch_overpass_data(query)

    if data is None:
        print(
            f"Overpass attractions for {city} unavailable; using fallback search."
        )
        wiki_results = search_wikipedia_attractions(city.strip(), latitude, longitude, limit=min(limit, 25))
        if wiki_results:
            return wiki_results
        return search_nominatim_attractions(
            city.strip(),
            center_lat=latitude,
            center_lon=longitude,
            limit=min(limit, 25)
        )

    attractions = []

    for element in data.get("elements", []):

        tags = element.get("tags", {})
        name = (
            tags.get("name:en")
            or tags.get("name")
            or tags.get("int_name")
            or tags.get("official_name")
        )
        if not name or not str(name).strip():
            continue

        # Nodes have direct coordinates.
        # Ways and relations generally use center coordinates.
        coordinates = element.get("center") or element

        attraction_latitude = coordinates.get("lat")
        attraction_longitude = coordinates.get("lon")

        if attraction_latitude is None or attraction_longitude is None:
            continue

        try:
            attraction_latitude = float(attraction_latitude)
            attraction_longitude = float(attraction_longitude)
        except (TypeError, ValueError):
            continue

        attraction_type = (
            tags.get("tourism")
            or tags.get("historic")
            or tags.get("leisure")
            or "tourist_attraction"
        )

        address_parts = [
            tags.get("addr:street"),
            tags.get("addr:suburb") or tags.get("addr:neighbourhood"),
            tags.get("addr:city") or city.strip()
        ]
        address = tags.get("addr:full") or ", ".join(p for p in address_parts if p)

        attraction = {
            "name": str(name).strip(),
            "category": attraction_type,
            "city": city,
            "latitude": attraction_latitude,
            "longitude": attraction_longitude,
            "distance_km": _calculate_distance(
                latitude,
                longitude,
                attraction_latitude,
                attraction_longitude
            ),
            "address": address,
            "description": tags.get("description", ""),
            "website": tags.get("website") or tags.get("contact:website") or "",
            "opening_hours": tags.get(
                "opening_hours",
                "Not available"
            ),
            "entry_fee": None,
            "rating": None,
            "source": "OpenStreetMap"
        }

        attractions.append(attraction)

    # Remove duplicates
    attractions = remove_duplicate_attractions(attractions)

    if not attractions:
        wiki_results = search_wikipedia_attractions(city.strip(), latitude, longitude, limit=min(limit, 25))
        if wiki_results:
            return wiki_results
        return search_nominatim_attractions(
            city.strip(),
            center_lat=latitude,
            center_lon=longitude,
            limit=min(limit, 25)
        )

    print(
        f"Successfully found {len(attractions)} attractions "
        f"for {city}."
    )

    return attractions[:limit]


def filter_attractions_by_category(attractions, category):
    """Filter attractions by category."""

    if not category:
        return attractions

    return [
        attraction
        for attraction in attractions
        if category.lower() in attraction["category"].lower()
    ]
