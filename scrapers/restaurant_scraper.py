from concurrent.futures import ThreadPoolExecutor
import requests
import math
import re
import json
import csv
import time


# =====================================================
# CONFIGURATION
# =====================================================

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
PHOTON_URL = "https://photon.komoot.io/api"

OVERPASS_URLS = [
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass-api.de/api/interpreter"
]

OPEN_METEO_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"

HEADERS = {
    "User-Agent": "RoamAITravelPlanner/2.0",
    "Accept": "application/json"
}

AMENITIES = [
    "restaurant",
    "cafe",
    "fast_food",
    "food_court",
    "ice_cream",
    "pub",
    "bar"
]

CACHE = {}
CACHE_TIME = 900


# =====================================================
# HELPER FUNCTIONS
# =====================================================

def clean_text(value):

    if value is None:
        return ""

    return re.sub(r"\s+", " ", str(value)).strip()


def get_tag(tags, keys):

    for key in keys:

        value = clean_text(tags.get(key))

        if value:
            return value

    return ""


def calculate_distance(lat1, lon1, lat2, lon2):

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


# =====================================================
# LOCATION SEARCH
# =====================================================

def get_city_coordinates(city):

    try:

        response = requests.get(
            OPEN_METEO_GEOCODE_URL,
            params={
                "name": city,
                "count": 1,
                "language": "en",
                "format": "json"
            },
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

    try:

        response = requests.get(
            NOMINATIM_URL,
            params={
                "q": city,
                "format": "json",
                "limit": 1
            },
            headers=HEADERS,
            timeout=10
        )

        response.raise_for_status()

        results = response.json()

        if not results:
            return None

        return {
            "latitude": float(results[0]["lat"]),
            "longitude": float(results[0]["lon"])
        }

    except requests.RequestException as error:

        print("Location error:", error)

        return None


# =====================================================
# RESTAURANT ADDRESS
# =====================================================

def extract_address(tags, city):

    full_address = get_tag(tags, ["addr:full"])

    if full_address:
        return full_address

    parts = [

        get_tag(tags, ["addr:housenumber"]),
        get_tag(tags, ["addr:street"]),
        get_tag(tags, ["addr:suburb", "addr:neighbourhood"]),
        get_tag(tags, ["addr:city"]) or city,
        get_tag(tags, ["addr:postcode"]),
        get_tag(tags, ["addr:state"]),
        get_tag(tags, ["addr:country"])

    ]

    return ", ".join(part for part in parts if part)


# =====================================================
# RESTAURANT RECOMMENDATION SCORE
# =====================================================

def calculate_restaurant_score(restaurant):

    score = 0

    if restaurant["name"]:
        score += 20

    if restaurant["address"]:
        score += 15

    if restaurant["cuisine"] != "Not specified":
        score += 15

    if restaurant["opening_hours"] != "Not available":
        score += 10

    if restaurant["phone"] != "Not available":
        score += 10

    if restaurant["website"] != "Not available":
        score += 5

    if restaurant.get("vegetarian", False):
        score += 5

    distance = restaurant["distance_km"]

    if distance <= 2:
        score += 20

    elif distance <= 5:
        score += 15

    elif distance <= 10:
        score += 10

    elif distance <= 20:
        score += 5

    return min(score, 100)


# =====================================================
# OVERPASS QUERY
# =====================================================

def build_overpass_query(lat, lon, radius):

    amenity_filter = "|".join(AMENITIES)

    return f"""
    [out:json][timeout:8];

    (
        node["amenity"~"{amenity_filter}"]
        (around:{radius},{lat},{lon});

        way["amenity"~"{amenity_filter}"]
        (around:{radius},{lat},{lon});
    );

    out center tags 150;
    """


def search_photon_restaurants(city, center_lat=None, center_lon=None, limit=30):
    """Fetch live OpenStreetMap restaurants/cafes via Komoot Photon API."""
    found = []
    seen = set()
    queries = [f"restaurant {city}", f"cafe {city}"]

    for q in queries:
        params = {"q": q, "limit": min(limit, 25)}
        if center_lat is not None and center_lon is not None:
            params["lat"] = center_lat
            params["lon"] = center_lon
        try:
            response = requests.get(
                PHOTON_URL,
                params=params,
                headers=HEADERS,
                timeout=6
            )
            response.raise_for_status()
            features = response.json().get("features", [])
        except (requests.RequestException, ValueError):
            continue

        for feat in features:
            props = feat.get("properties") or {}
            coords = (feat.get("geometry") or {}).get("coordinates") or []
            if len(coords) < 2:
                continue
            osm_value = clean_text(props.get("osm_value")).lower()
            osm_key = clean_text(props.get("osm_key")).lower()
            if osm_key and osm_key != "amenity":
                continue
            if osm_value and osm_value not in AMENITIES:
                continue

            name = clean_text(props.get("name"))
            if not name or name.lower() in seen:
                continue
            seen.add(name.lower())

            try:
                r_lon = float(coords[0])
                r_lat = float(coords[1])
            except (TypeError, ValueError):
                continue

            distance = (
                calculate_distance(center_lat, center_lon, r_lat, r_lon)
                if center_lat is not None and center_lon is not None
                else 0.0
            )
            if center_lat is not None and distance > 35:
                continue

            addr_parts = [
                clean_text(props.get("housenumber")),
                clean_text(props.get("street")),
                clean_text(props.get("district") or props.get("locality")),
                clean_text(props.get("city")) or city,
                clean_text(props.get("state")),
            ]
            address = ", ".join(p for p in addr_parts if p) or city

            restaurant = {
                "name": name,
                "category": osm_value or "restaurant",
                "cuisine": "Not specified",
                "city": city,
                "latitude": r_lat,
                "longitude": r_lon,
                "address": address,
                "phone": "Not available",
                "website": "Not available",
                "email": "Not available",
                "opening_hours": "Not available",
                "vegetarian": False,
                "vegan": False,
                "halal": False,
                "wheelchair": "Not specified",
                "takeaway": False,
                "delivery": False,
                "outdoor_seating": False,
                "distance_km": distance,
                "map_url": f"https://www.google.com/maps/search/?api=1&query={r_lat},{r_lon}",
                "price": None,
                "rating": None,
                "source": "OpenStreetMap (Photon)",
                "osm_id": props.get("osm_id"),
                "recommendation_score": 0
            }
            restaurant["recommendation_score"] = calculate_restaurant_score(restaurant)
            found.append(restaurant)
            if len(found) >= limit:
                return found

    return found


def search_nominatim_restaurants(city, center_lat=None, center_lon=None, limit=25):
    """Fallback restaurant discovery via Nominatim when Overpass is busy."""
    queries = [
        f"restaurant in {city}",
        f"cafe in {city}",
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
                    "limit": 15
                },
                headers=HEADERS,
                timeout=8
            )
            response.raise_for_status()
            results = response.json()
        except (requests.RequestException, ValueError):
            continue

        for result in results:
            name = clean_text(
                result.get("namedetails", {}).get("name:en")
                or result.get("namedetails", {}).get("name")
                or result.get("name")
            )
            if not name or name.lower() in seen:
                continue
            seen.add(name.lower())

            try:
                r_lat = float(result["lat"])
                r_lon = float(result["lon"])
            except (KeyError, TypeError, ValueError):
                continue

            distance = (
                calculate_distance(center_lat, center_lon, r_lat, r_lon)
                if center_lat is not None and center_lon is not None
                else 0.0
            )
            extratags = result.get("extratags") or {}
            cuisine = clean_text(extratags.get("cuisine")) or "Not specified"

            restaurant = {
                "name": name,
                "category": clean_text(result.get("type")) or "restaurant",
                "cuisine": cuisine,
                "city": city,
                "latitude": r_lat,
                "longitude": r_lon,
                "address": result.get("display_name") or city,
                "phone": clean_text(extratags.get("phone")) or "Not available",
                "website": clean_text(extratags.get("website")) or "Not available",
                "email": "Not available",
                "opening_hours": clean_text(extratags.get("opening_hours")) or "Not available",
                "vegetarian": extratags.get("diet:vegetarian") == "yes",
                "vegan": extratags.get("diet:vegan") == "yes",
                "halal": extratags.get("diet:halal") == "yes",
                "wheelchair": extratags.get("wheelchair") or "Not specified",
                "takeaway": extratags.get("takeaway") == "yes",
                "delivery": extratags.get("delivery") == "yes",
                "outdoor_seating": extratags.get("outdoor_seating") == "yes",
                "distance_km": distance,
                "map_url": f"https://www.google.com/maps/search/?api=1&query={r_lat},{r_lon}",
                "price": None,
                "rating": None,
                "source": "OpenStreetMap place search",
                "osm_id": result.get("osm_id"),
                "recommendation_score": 0
            }
            restaurant["recommendation_score"] = calculate_restaurant_score(restaurant)
            found.append(restaurant)
            if len(found) >= limit:
                return found

    return found


# =====================================================
# FETCH RESTAURANT DATA
# =====================================================

def fetch_overpass_data(query):

    for url in OVERPASS_URLS:

        try:

            response = requests.post(
                url,
                data={"data": query},
                headers=HEADERS,
                timeout=8
            )

            response.raise_for_status()

            data = response.json()

            if "elements" in data:
                return data["elements"]

        except (requests.RequestException, ValueError) as error:

            print("Server error:", error)

            continue

    return []


# =====================================================
# RESTAURANT SEARCH
# =====================================================

def search_restaurants(
    city,
    radius=10000,
    limit=50,
    lat=None,
    lon=None
):

    if not city:
        return []

    cache_key = (city.lower(), radius, limit)

    if cache_key in CACHE:

        timestamp, data = CACHE[cache_key]

        if data and time.time() - timestamp < CACHE_TIME:
            return data.copy()

    if lat is None or lon is None:
        location = get_city_coordinates(city)

        if not location:
            photon_only = search_photon_restaurants(city, limit=min(limit, 25))
            if photon_only:
                return photon_only
            return search_nominatim_restaurants(city, limit=min(limit, 25))

        lat = location["latitude"]
        lon = location["longitude"]
    else:
        lat = float(lat)
        lon = float(lon)

    query = build_overpass_query(
        lat,
        lon,
        radius
    )

    with ThreadPoolExecutor(max_workers=2) as pool:
        overpass_future = pool.submit(fetch_overpass_data, query)
        photon_future = pool.submit(
            search_photon_restaurants,
            city,
            center_lat=lat,
            center_lon=lon,
            limit=min(limit, 30)
        )
        try:
            elements = overpass_future.result(timeout=14)
        except Exception:
            elements = []
        try:
            photon_results = photon_future.result(timeout=8)
        except Exception:
            photon_results = []

    restaurants = []

    for element in elements:

        tags = element.get("tags", {})

        coordinates = element.get("center", element)

        restaurant_lat = coordinates.get("lat")
        restaurant_lon = coordinates.get("lon")

        if restaurant_lat is None or restaurant_lon is None:
            continue

        name = get_tag(
            tags,
            ["name:en", "name", "official_name", "alt_name", "brand"]
        )

        if not name:
            continue

        restaurant_lat = float(restaurant_lat)
        restaurant_lon = float(restaurant_lon)

        category = get_tag(tags, ["amenity"]) or "restaurant"

        cuisine = get_tag(tags, ["cuisine"])

        address = extract_address(tags, city)

        phone = get_tag(
            tags,
            ["phone", "contact:phone"]
        )

        website = get_tag(
            tags,
            ["website", "contact:website"]
        )

        email = get_tag(
            tags,
            ["email", "contact:email"]
        )

        opening_hours = get_tag(
            tags,
            ["opening_hours"]
        )

        distance = calculate_distance(
            lat,
            lon,
            restaurant_lat,
            restaurant_lon
        )

        map_url = (
            "https://www.google.com/maps/search/?api=1"
            f"&query={restaurant_lat},{restaurant_lon}"
        )

        restaurant = {

            "name": name,

            "category": category,

            "cuisine": cuisine or "Not specified",

            "city": city,

            "latitude": restaurant_lat,

            "longitude": restaurant_lon,

            "address": address or "Address not available",

            "phone": phone or "Not available",

            "website": website or "Not available",

            "email": email or "Not available",

            "opening_hours": opening_hours or "Not available",

            "vegetarian": get_tag(
                tags,
                ["diet:vegetarian"]
            ) == "yes",

            "vegan": get_tag(
                tags,
                ["diet:vegan"]
            ) == "yes",

            "halal": get_tag(
                tags,
                ["diet:halal"]
            ) == "yes",

            "wheelchair": get_tag(
                tags,
                ["wheelchair"]
            ) or "Not specified",

            "takeaway": get_tag(
                tags,
                ["takeaway"]
            ) == "yes",

            "delivery": get_tag(
                tags,
                ["delivery"]
            ) == "yes",

            "outdoor_seating": get_tag(
                tags,
                ["outdoor_seating"]
            ) == "yes",

            "distance_km": distance,

            "map_url": map_url,

            "price": None,

            "rating": None,

            "source": "OpenStreetMap",

            "osm_id": element.get("id"),

            "recommendation_score": 0

        }

        restaurant["recommendation_score"] = (
            calculate_restaurant_score(restaurant)
        )

        restaurants.append(restaurant)

    restaurants = remove_duplicates(restaurants)

    restaurants = sort_restaurants(
        restaurants,
        "recommended"
    )

    restaurants = restaurants[:limit]

    if not restaurants and photon_results:
        restaurants = photon_results[:limit]

    if not restaurants:
        restaurants = search_nominatim_restaurants(
            city,
            center_lat=lat,
            center_lon=lon,
            limit=min(limit, 25)
        )

    if restaurants:
        CACHE[cache_key] = (time.time(), restaurants)

    return restaurants


# =====================================================
# REMOVE DUPLICATES
# =====================================================

def remove_duplicates(restaurants):

    unique = []

    seen = set()

    for restaurant in restaurants:

        key = (

            restaurant["name"].lower(),

            round(restaurant["latitude"], 5),

            round(restaurant["longitude"], 5)

        )

        if key not in seen:

            seen.add(key)

            unique.append(restaurant)

    return unique


# =====================================================
# SORT RESTAURANTS
# =====================================================

def sort_restaurants(restaurants, sort_by="recommended"):

    if sort_by == "nearest":

        return sorted(
            restaurants,
            key=lambda x: x["distance_km"]
        )

    elif sort_by == "farthest":

        return sorted(
            restaurants,
            key=lambda x: x["distance_km"],
            reverse=True
        )

    elif sort_by == "name":

        return sorted(
            restaurants,
            key=lambda x: x["name"].lower()
        )

    elif sort_by == "cuisine":

        return sorted(
            restaurants,
            key=lambda x: x["cuisine"].lower()
        )

    else:

        return sorted(
            restaurants,
            key=lambda x: (
                -x["recommendation_score"],
                x["distance_km"]
            )
        )


# =====================================================
# FILTER BY CUISINE
# =====================================================

def get_restaurants_by_cuisine(city, cuisine, limit=30):

    restaurants = search_restaurants(
        city,
        limit=200
    )

    cuisine = cuisine.lower()

    filtered = [

        restaurant

        for restaurant in restaurants

        if cuisine in restaurant["cuisine"].lower()

    ]

    return filtered[:limit]


# =====================================================
# FILTER BY CATEGORY
# =====================================================

def get_restaurants_by_category(city, category, limit=30):

    restaurants = search_restaurants(
        city,
        limit=200
    )

    category = category.lower()

    filtered = [

        restaurant

        for restaurant in restaurants

        if category in restaurant["category"].lower()

    ]

    return filtered[:limit]


# =====================================================
# VEGETARIAN RESTAURANTS
# =====================================================

def get_vegetarian_restaurants(city, limit=30):

    restaurants = search_restaurants(city, limit=200)

    return [

        restaurant

        for restaurant in restaurants

        if restaurant["vegetarian"]

    ][:limit]


# =====================================================
# VEGAN RESTAURANTS
# =====================================================

def get_vegan_restaurants(city, limit=30):

    restaurants = search_restaurants(city, limit=200)

    return [

        restaurant

        for restaurant in restaurants

        if restaurant["vegan"]

    ][:limit]


# =====================================================
# RESTAURANT DETAILS
# =====================================================

def get_restaurant_details(city, restaurant_name):

    restaurants = search_restaurants(
        city,
        limit=200
    )

    restaurant_name = restaurant_name.lower()

    for restaurant in restaurants:

        if restaurant_name in restaurant["name"].lower():

            return restaurant

    return None


# =====================================================
# FILTER BY DISTANCE
# =====================================================

def get_nearby_restaurants(city, max_distance=5):

    restaurants = search_restaurants(
        city,
        limit=200
    )

    return [

        restaurant

        for restaurant in restaurants

        if restaurant["distance_km"] <= max_distance

    ]


# =====================================================
# RESTAURANT STATISTICS
# =====================================================

def get_restaurant_statistics(restaurants):

    return {

        "total_restaurants": len(restaurants),

        "vegetarian_count": sum(
            r["vegetarian"] for r in restaurants
        ),

        "vegan_count": sum(
            r["vegan"] for r in restaurants
        ),

        "with_phone": sum(
            r["phone"] != "Not available"
            for r in restaurants
        ),

        "with_website": sum(
            r["website"] != "Not available"
            for r in restaurants
        ),

        "with_opening_hours": sum(
            r["opening_hours"] != "Not available"
            for r in restaurants
        )

    }


# =====================================================
# EXPORT TO CSV
# =====================================================

def export_to_csv(restaurants, filename="restaurants.csv"):

    if not restaurants:
        return None

    fields = list(restaurants[0].keys())

    with open(
        filename,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()

        for restaurant in restaurants:

            row = restaurant.copy()

            writer.writerow(row)

    return filename


# =====================================================
# EXPORT TO JSON
# =====================================================

def export_to_json(restaurants, filename="restaurants.json"):

    with open(
        filename,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            restaurants,
            file,
            indent=4,
            ensure_ascii=False
        )

    return filename


# =====================================================
# MAIN PROGRAM TEST
# =====================================================

if __name__ == "__main__":

    city = input("Enter destination: ")

    restaurants = search_restaurants(
        city,
        radius=5000,
        limit=30
    )

    print("\nRestaurants found:", len(restaurants))

    for restaurant in restaurants:

        print("\n-----------------------------")

        print("Name:", restaurant["name"])

        print("Cuisine:", restaurant["cuisine"])

        print("Category:", restaurant["category"])

        print("Distance:", restaurant["distance_km"], "KM")

        print("Address:", restaurant["address"])

        print("Phone:", restaurant["phone"])

        print("Website:", restaurant["website"])

        print("Opening Hours:", restaurant["opening_hours"])

        print("Vegetarian:", restaurant["vegetarian"])

        print("Vegan:", restaurant["vegan"])

        print("Recommendation Score:",
              restaurant["recommendation_score"])

        print("Google Maps:", restaurant["map_url"])

    print("\nStatistics:")

    print(get_restaurant_statistics(restaurants))

    if restaurants:

        export_to_csv(restaurants)

        export_to_json(restaurants)

        print("\nCSV and JSON files exported successfully!")