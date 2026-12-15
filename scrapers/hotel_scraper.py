
"""
RoamAI - Worldwide Hotel Scraper

Collects and cleans hotel/accommodation data using
OpenStreetMap, Nominatim and Overpass API.

No AI API key required.
"""

import requests
import time
import math
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from urllib.parse import quote
from bs4 import BeautifulSoup


# --------------------------------------------------
# API CONFIGURATION
# --------------------------------------------------

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

OVERPASS_SERVERS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter"
]

HEADERS = {
    "User-Agent": "RoamAITravelPlanner/1.0 (travel research application)",
    "Accept": "application/json"
}


# --------------------------------------------------
# DISTANCE CALCULATION
# --------------------------------------------------

def calculate_distance(lat1, lon1, lat2, lon2):
    """
    Calculate distance between two coordinates in kilometres.
    Uses the Haversine formula.
    """

    earth_radius = 6371

    lat1 = math.radians(float(lat1))
    lon1 = math.radians(float(lon1))
    lat2 = math.radians(float(lat2))
    lon2 = math.radians(float(lon2))

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return round(earth_radius * c, 2)


# --------------------------------------------------
# CITY LOCATION
# --------------------------------------------------

def get_city_coordinates(city):
    """
    Find the geographical coordinates of a city.
    """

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
                "longitude": float(results[0]["longitude"]),
                "display_name": results[0].get("name", city),
                "address": {}
            }
    except (requests.RequestException, ValueError, KeyError, TypeError):
        pass

    params = {
        "q": city,
        "format": "json",
        "limit": 1,
        "addressdetails": 1
    }

    try:
        response = requests.get(
            NOMINATIM_URL,
            params=params,
            headers=HEADERS,
            timeout=8
        )

        response.raise_for_status()

        results = response.json()

        if not results:
            return None

        result = results[0]

        return {
            "latitude": float(result["lat"]),
            "longitude": float(result["lon"]),
            "display_name": result["display_name"],
            "address": result.get("address", {})
        }

    except (requests.RequestException, ValueError, KeyError) as error:
        print(f"Location search error: {error}")
        return None


# --------------------------------------------------
# ADDRESS EXTRACTION
# --------------------------------------------------

def extract_address(tags, city):
    """
    Construct a readable address using available OSM tags.

    Missing address information is not invented.
    """

    full_address = tags.get("addr:full")

    if full_address:
        return full_address

    parts = []

    house_number = tags.get("addr:housenumber")
    street = tags.get("addr:street")

    if house_number:
        parts.append(house_number)

    if street:
        parts.append(street)

    for key in [
        "addr:neighbourhood",
        "addr:suburb",
        "addr:quarter",
        "addr:district",
        "addr:city",
        "addr:state",
        "addr:postcode",
        "addr:country"
    ]:
        value = tags.get(key)

        if value and value not in parts:
            parts.append(value)

    if not any(
        tags.get(key)
        for key in [
            "addr:city",
            "addr:suburb",
            "addr:district"
        ]
    ):
        parts.append(city)

    return ", ".join(parts) if parts else "Address not available"


# --------------------------------------------------
# HOTEL QUALITY SCORE
# --------------------------------------------------

def calculate_hotel_score(hotel, destination_lat, destination_lon):
    """
    Calculate a basic data-quality and proximity score.

    This is NOT a customer review rating.
    """

    score = 0

    # Name available
    if hotel.get("name"):
        score += 20

    # Address available
    if hotel.get("address") != "Address not available":
        score += 20

    # Phone available
    if hotel.get("phone"):
        score += 10

    # Website available
    if hotel.get("website"):
        score += 10

    # Star classification available
    if hotel.get("stars") not in [
        None,
        "",
        "Not available"
    ]:
        score += 15

    # Distance from city centre
    distance = calculate_distance(
        destination_lat,
        destination_lon,
        hotel["latitude"],
        hotel["longitude"]
    )

    if distance <= 3:
        score += 25
    elif distance <= 5:
        score += 20
    elif distance <= 10:
        score += 15
    elif distance <= 20:
        score += 10
    else:
        score += 5

    return min(score, 100)


# --------------------------------------------------
# OVERPASS QUERY
# --------------------------------------------------

def build_overpass_query(latitude, longitude, radius):
    """
    Create an Overpass query for accommodation.
    """

    return f"""
    [out:json][timeout:12];

    (
      node["tourism"~"hotel|hostel|guest_house|motel|apartment|resort|chalet"]
      (around:{radius},{latitude},{longitude});

      way["tourism"~"hotel|hostel|guest_house|motel|apartment|resort|chalet"]
      (around:{radius},{latitude},{longitude});
    );

    out center tags 100;
    """


# --------------------------------------------------
# FETCH HOTEL DATA
# --------------------------------------------------

def fetch_overpass_data(query):
    """
    Try multiple Overpass servers.

    Returns data from the first successful server.
    """

    for server in OVERPASS_SERVERS:

        try:
            response = requests.post(
                server,
                data={"data": query},
                headers=HEADERS,
                timeout=15
            )

            response.raise_for_status()

            data = response.json()

            return data.get("elements", [])

        except (requests.RequestException, ValueError) as error:
            print(f"Overpass server failed: {server} - {error}")

    return []


# --------------------------------------------------
# MAIN HOTEL SEARCH
# --------------------------------------------------

def search_hotels(city, radius=10000, limit=30, lat=None, lon=None):
    """
    Search accommodation around a city.

    Args:
        city: City or destination name.
        radius: Search radius in metres.
        limit: Maximum number of results.

    Returns:
        List of hotel dictionaries.
    """

    if lat is None or lon is None:
        location = get_city_coordinates(city)

        if not location:
            return []

        latitude = location["latitude"]
        longitude = location["longitude"]
    else:
        latitude = float(lat)
        longitude = float(lon)

    query = build_overpass_query(
        latitude,
        longitude,
        radius
    )

    elements = fetch_overpass_data(query)

    hotels = []

    for element in elements:

        tags = element.get("tags", {})

        name = (
            tags.get("name:en")
            or tags.get("name")
            or tags.get("int_name")
            or tags.get("official_name")
        )

        # Ignore unnamed accommodation records
        if not name:
            continue

        coordinates = element.get("center", element)

        hotel_lat = coordinates.get("lat")
        hotel_lon = coordinates.get("lon")

        if hotel_lat is None or hotel_lon is None:
            continue

        hotel_lat = float(hotel_lat)
        hotel_lon = float(hotel_lon)

        hotel_type = tags.get("tourism", "accommodation")

        address = extract_address(tags, city)

        website = (
            tags.get("website")
            or tags.get("contact:website")
            or ""
        )

        if website and not website.startswith(
            ("http://", "https://")
        ):
            website = "https://" + website

        phone = (
            tags.get("phone")
            or tags.get("contact:phone")
            or ""
        )

        stars = tags.get("stars", "Not available")

        hotel = {
            "name": name,
            "type": hotel_type,
            "city": city,
            "latitude": hotel_lat,
            "longitude": hotel_lon,
            "address": address,
            "phone": phone,
            "website": website,
            "stars": stars,
            "price": None,
            "rating": None,
            "distance_km": calculate_distance(
                latitude,
                longitude,
                hotel_lat,
                hotel_lon
            ),
            "map_url": (
                "https://www.google.com/maps/search/?api=1&query="
                + quote(name + " " + city)
            ),
            "source": "OpenStreetMap"
        }

        hotel["recommendation_score"] = calculate_hotel_score(
            hotel,
            latitude,
            longitude
        )

        hotels.append(hotel)

    # Remove duplicate records
    unique_hotels = []
    seen = set()

    for hotel in hotels:

        key = (
            hotel["name"].strip().lower(),
            round(hotel["latitude"], 5),
            round(hotel["longitude"], 5)
        )

        if key not in seen:
            seen.add(key)
            unique_hotels.append(hotel)

    # Prioritise complete records and nearby accommodation
    unique_hotels.sort(
        key=lambda hotel: (
            hotel["recommendation_score"],
            -hotel["distance_km"]
        ),
        reverse=True
    )

    return unique_hotels[:limit]


def search_nominatim_hotels(city, limit=12):
    """Discover real hotel names worldwide through Nominatim."""

    queries = [
        f"hotel in {city}",
        f"hotels in {city}",
        f"accommodation in {city}"
    ]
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
                    "extratags": 1,
                    "namedetails": 1,
                    "limit": limit
                },
                headers=HEADERS,
                timeout=20
            )
            response.raise_for_status()
            results = response.json()
        except (requests.RequestException, ValueError):
            continue

        for result in results:
            name = (
                result.get("namedetails", {}).get("name")
                or result.get("name")
                or ""
            )
            name = str(name).strip()
            if not name:
                continue

            key = name.lower()
            if key in seen:
                continue
            seen.add(key)

            found.append({
                "name": name,
                "type": "hotel",
                "city": city,
                "latitude": float(result["lat"]),
                "longitude": float(result["lon"]),
                "address": result.get("display_name", city),
                "phone": "",
                "website": "",
                "stars": "Not available",
                "price": None,
                "rating": None,
                "distance_km": None,
                "source": "OpenStreetMap place search"
            })

            if len(found) >= limit:
                return found

    return found


def search_hotels_any_destination(city, radius=10000, limit=30,
                                   checkin=None, checkout=None,
                                   adults=2, rooms=1, lat=None, lon=None):
    """
    General hotel search for every destination.

    Runs live Booking search and OpenStreetMap search in parallel so
    bot-challenged responses never block OpenStreetMap results.
    """

    with ThreadPoolExecutor(max_workers=2) as pool:
        booking_future = pool.submit(
            search_booking_hotels,
            city,
            checkin=checkin,
            checkout=checkout,
            adults=adults,
            rooms=rooms,
            limit=limit
        )
        osm_future = pool.submit(
            search_hotels,
            city,
            radius=radius,
            limit=limit,
            lat=lat,
            lon=lon
        )

        try:
            live = booking_future.result(timeout=6)
        except Exception:
            live = []

        try:
            mapped = osm_future.result(timeout=18)
        except Exception:
            mapped = []

    if live:
        if mapped:
            osm_by_name = {h["name"].strip().lower(): h for h in mapped}
            for item in live:
                match = osm_by_name.get(item["name"].strip().lower())
                if match:
                    item["latitude"] = match["latitude"]
                    item["longitude"] = match["longitude"]
                    item["distance_km"] = match["distance_km"]
                    if item["stars"] == "Not available":
                        item["stars"] = match["stars"]
        return live

    if mapped:
        return mapped

    place_hotels = search_nominatim_hotels(city, limit=limit)
    if place_hotels:
        return place_hotels

    return [
        {
            "name": f"Hotels in {city}",
            "type": "hotel",
            "city": city,
            "latitude": None,
            "longitude": None,
            "address": f"Live accommodation search for {city}",
            "phone": "",
            "website": "",
            "stars": "Not available",
            "price": None,
            "rating": None,
            "distance_km": None,
            "source": "Live search fallback"
        }
    ]


# --------------------------------------------------
# LIVE HOTEL PRICE SEARCH
# --------------------------------------------------

def search_booking_hotels(city, checkin=None, checkout=None,
                          adults=2, rooms=1, limit=12):
    """
    Search publicly accessible Booking.com search results.

    Returns named properties with prices only when Booking exposes a
    parseable live price. This function does not invent fallback rates.
    """

    params = {
        "ss": city,
        "group_adults": adults,
        "no_rooms": rooms,
        "group_children": 0
    }

    if checkin:
        params["checkin"] = str(checkin)
    if checkout:
        params["checkout"] = str(checkout)

    try:
        response = requests.get(
            "https://www.booking.com/searchresults.html",
            params=params,
            headers=HEADERS,
            timeout=5
        )
        response.raise_for_status()
    except requests.RequestException as error:
        print(f"Live hotel search failed: {error}")
        return []

    soup = BeautifulSoup(response.text, "lxml")
    cards = soup.select('[data-testid="property-card"]')
    if not cards:
        return []

    live_hotels = []

    for card in cards[:limit]:
        title_element = card.select_one('[data-testid="title"]')
        if not title_element:
            continue

        name = title_element.get_text(" ", strip=True)
        if not name:
            continue

        address_element = card.select_one('[data-testid="address"]')
        address = (
            address_element.get_text(" ", strip=True)
            if address_element
            else city
        )

        price_element = card.select_one(
            '[data-testid="price-and-discounted-price"], '
            '.bui-price-display__value'
        )
        price = None

        if price_element:
            price_text = price_element.get_text(" ", strip=True)
            numeric = re.findall(r"[\d][\d,]*", price_text)
            if numeric:
                try:
                    parsed_price = float(numeric[-1].replace(",", ""))
                    if parsed_price >= 100:
                        price = parsed_price
                except (TypeError, ValueError):
                    price = None

        link_element = card.select_one('a[data-testid="title-link"]')
        if not link_element:
            link_element = card.find("a", href=True)

        website = ""
        if link_element:
            href = link_element.get("href", "")
            website = (
                href
                if href.startswith("http")
                else "https://www.booking.com" + href
            )

        rating_element = card.select_one('[data-testid="review-score"]')
        rating = None
        if rating_element:
            rating_match = re.search(
                r"\d+(?:\.\d+)?",
                rating_element.get_text(" ", strip=True)
            )
            if rating_match:
                rating = float(rating_match.group())

        live_hotels.append({
            "name": name,
            "type": "hotel",
            "city": city,
            "address": address,
            "latitude": None,
            "longitude": None,
            "distance_km": None,
            "phone": "",
            "website": website,
            "stars": "Not available",
            "price": price,
            "rating": rating,
            "source": "Booking.com live search"
        })

    return live_hotels


# --------------------------------------------------
# FIND PARTICULAR HOTEL
# --------------------------------------------------

def get_hotel_details(city, hotel_name):
    """
    Find a particular hotel by name.
    """

    hotels = search_hotels(city, limit=100)

    for hotel in hotels:

        if hotel_name.lower() in hotel["name"].lower():
            return hotel

    return None
