import math
import os
import tempfile
import time
import json
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from datetime import date, timedelta
from html import escape
from urllib.parse import quote, urlencode

import pandas as pd
import requests
import streamlit as st
from geopy.distance import geodesic

from database.database import (
    initialize_database,
    save_trip,
    get_saved_trips,
    delete_trip,
    save_favourite,
    get_favourites,
    delete_favourite
)
from scrapers.hotel_scraper import (
    search_hotels,
    search_booking_hotels,
    search_hotels_any_destination
)
from scrapers.restaurant_scraper import search_restaurants
from scrapers.attraction_scraper import (
    search_attractions,
    filter_attractions_by_category
)
from scrapers.weather_scraper import get_weather, get_weather_description
from scrapers.destination_scraper import get_destination_details
from algorithms.recommendation import (
    recommend_hotels,
    recommend_restaurants,
    recommend_attractions
)
from algorithms.budget_optimizer import optimize_budget, get_budget_status
from algorithms.route_optimizer import optimize_route
from algorithms.itinerary_generator import generate_itinerary
from algorithms.transport_calculator import compare_transport_modes
from utils.currency import convert_currency, get_exchange_rate, get_supported_currencies
from utils.distance import estimate_travel_time
from utils.pdf_generator import generate_travel_pdf

try:
    import folium
    from streamlit_folium import st_folium
    HAS_FOLIUM = True
except ImportError:
    HAS_FOLIUM = False


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="RoamAI | Travel, thoughtfully planned",
    page_icon="✦",
    layout="wide"
)

try:
    initialize_database()
except Exception as e:
    print("Database warning:", e)


CURRENCY = "INR"
SYMBOL = "₹"

st.session_state.setdefault("trip", None)
st.session_state.setdefault("itinerary", {})
st.session_state.setdefault("trip_preferences", {})


# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;700;800&display=swap');

:root {
    --ink: #10243e;
    --sea: #0b6e6e;
    --coral: #e4572e;
    --line: #e3e8ef;
    --muted: #5b6b82;
    --soft: #f3f7f8;
}

html, body, .stApp, .stMarkdown, button, input, label, h1, h2, h3, h4 {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}

.stApp {
    background: #fff;
    color: var(--ink);
}

h1, h2, h3, h4, label p,
[data-testid="stMetric"] *,
[data-testid="stTab"] p {
    color: var(--ink) !important;
}

[data-testid="stHeader"],
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"] {
    display: none;
}

.block-container {
    max-width: 1200px;
    padding: 0 1.5rem 2rem;
}

.topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 16px 0;
    border-bottom: 1px solid var(--line);
}

.logo {
    font-size: 1.5rem;
    font-weight: 800;
}

.logo span {
    color: var(--coral);
}

.tag {
    color: var(--muted);
    font-size: .9rem;
}

.hero {
    margin-top: 20px;
    border-radius: 24px;
    padding: 72px 48px 110px;
    background:
        linear-gradient(90deg, rgba(8,25,45,.88), rgba(8,25,45,.25)),
        url('https://images.unsplash.com/photo-1470770841072-f978cf4d019e?auto=format&fit=crop&w=1900&q=85')
        center/cover;
}

.hero h1 {
    color: #fff !important;
    font-size: clamp(2.2rem,5vw,3.8rem);
    font-weight: 800;
    line-height: 1.1;
    max-width: 680px;
}

.hero p {
    color: #e8eef6;
    font-size: 1.1rem;
    max-width: 560px;
}

.st-key-search {
    background: #fff;
    border-radius: 18px;
    padding: 22px;
    margin: -72px 24px 24px;
    box-shadow: 0 14px 40px rgba(16,36,62,.16);
    position: relative;
}

[data-testid="stForm"] {
    border: 0;
    padding: 0;
}

[data-baseweb="input"],
[data-baseweb="base-input"],
[data-baseweb="select"] > div,
input,
[data-testid="stNumberInput"] button,
[data-baseweb="popover"] ul,
[data-baseweb="popover"] li {
    background: #f5f7fa !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink);
}

[data-baseweb="select"] * {
    color: var(--ink) !important;
}

[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea {
    background: #fff !important;
    color: #10243e !important;
    -webkit-text-fill-color: #10243e !important;
    caret-color: #10243e !important;
    opacity: 1 !important;
}

[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stTextInput"] [data-baseweb="base-input"],
[data-testid="stTextInput"] > div,
[data-testid="stTextInput"] > div > div,
[data-testid="stTextInput"] > div > div > div {
    background: #fff !important;
    border-color: #9aa8b5 !important;
}

[data-testid="stTextInput"] input::placeholder,
[data-testid="stNumberInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
    color: #6b7b93 !important;
    -webkit-text-fill-color: #6b7b93 !important;
    opacity: 1 !important;
}

[data-testid="stMetric"] {
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 16px;
}

.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] > button,
.stLinkButton > a {
    background: var(--coral);
    color: #fff !important;
    border: 0;
    border-radius: 10px;
    font-weight: 700;
    padding: .6rem 1rem;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    filter: brightness(.92);
    color: #fff;
}

.steps {
    display: grid;
    grid-template-columns: repeat(auto-fit,minmax(240px,1fr));
    gap: 16px;
    margin: 28px 0;
}

.step {
    border: 1px solid var(--line);
    border-radius: 16px;
    padding: 20px;
    background: var(--soft);
}

.step b {
    display: block;
    font-size: 1.05rem;
    margin-bottom: 4px;
}

.step span {
    color: var(--muted);
    font-size: .92rem;
}

.note {
    border-radius: 12px;
    padding: 12px 16px;
    margin: 8px 0;
    font-size: .93rem;
}

.note.ok {
    background: #e7f6ee;
    color: #14693f;
}

.note.warn {
    background: #fdf0e6;
    color: #a34a14;
}

.grid {
    display: grid;
    grid-template-columns: repeat(auto-fill,minmax(260px,1fr));
    gap: 20px;
    margin: 16px 0;
}

.ticket {
    border: 1px solid var(--line);
    border-radius: 16px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    background: #fff;
    overflow-wrap: anywhere;
}

.ticket:before {
    content: "";
    height: 8px;
    background: linear-gradient(90deg,var(--sea),#38b2a3);
}

.ticket:hover {
    box-shadow: 0 10px 28px rgba(16,36,62,.12);
}

.ticket .body {
    padding: 18px;
    flex: 1;
}

.ticket h4 {
    font-size: 1.1rem;
    margin: 0 0 6px;
    padding: 0;
    color: var(--ink);
}

.ticket small {
    display: block;
    color: var(--muted);
    margin-top: 4px;
}

.ticket .stub {
    padding: 12px 18px;
    border-top: 1px solid var(--line);
    display: flex;
    gap: 16px;
    flex-wrap: wrap;
}

.ticket .stub a {
    color: var(--sea);
    font-weight: 700;
    text-decoration: none;
}

.badge {
    display: inline-block;
    background: var(--coral);
    color: #fff;
    border-radius: 20px;
    font-size: .72rem;
    font-weight: 700;
    padding: 2px 10px;
    margin-bottom: 8px;
}

.day {
    border: 1px solid var(--line);
    border-radius: 16px;
    overflow: hidden;
    margin: 6px 0 18px;
}

.dayhead {
    background: var(--ink);
    color: #fff;
    padding: 14px 20px;
    font-weight: 800;
    font-size: 1.1rem;
    display: flex;
    justify-content: space-between;
}

.dayhead span {
    font-weight: 500;
    font-size: .85rem;
    opacity: .8;
}

.slot {
    display: grid;
    grid-template-columns: 150px 1fr;
    gap: 14px;
    padding: 14px 20px;
    border-top: 1px solid var(--line);
}

.slot .when {
    color: var(--coral);
    font-weight: 700;
    font-size: .78rem;
    text-transform: uppercase;
    letter-spacing: .05em;
    padding-top: 3px;
}

.slot b {
    display: block;
    color: var(--ink);
}

.slot small {
    display: block;
    color: var(--muted);
}

.slot a {
    color: var(--sea);
    font-weight: 700;
    text-decoration: none;
    font-size: .85rem;
}

.journey {
    background: #f3f7f8;
    border: 1px solid var(--line);
    border-radius: 18px;
    padding: 22px;
    margin: 20px 0;
}

.journey-label {
    color: var(--coral);
    font-size: .75rem;
    font-weight: 800;
    letter-spacing: .1em;
}

.journey-route {
    font-size: 1.7rem;
    font-weight: 800;
    color: var(--ink);
    margin: 8px 0;
    overflow-wrap: anywhere;
}

.journey-meta {
    color: var(--muted);
    font-size: .9rem;
}

.foot {
    background: var(--ink);
    color: #c7d2e3;
    border-radius: 20px;
    padding: 30px;
    margin-top: 48px;
    display: flex;
    justify-content: space-between;
    gap: 24px;
    flex-wrap: wrap;
}

.foot b {
    color: #fff;
    display: block;
    margin-bottom: 6px;
}

@media(max-width:700px) {
    .hero {
        padding: 44px 22px 96px;
    }

    .st-key-search {
        margin: -60px 6px 16px;
    }

    .slot {
        grid-template-columns: 1fr;
        gap: 2px;
    }

    .journey-route {
        font-size: 1.3rem;
    }
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# CONSTANTS
# =========================================================

STYLE_COSTS = {
    "budget": {
        "meal": 250,
        "activity": 100,
        "transport": 500
    },
    "standard": {
        "meal": 500,
        "activity": 200,
        "transport": 900
    },
    "luxury": {
        "meal": 1500,
        "activity": 400,
        "transport": 2200
    }
}

STAR_PRICE = {
    1: 1500,
    2: 2500,
    3: 4000,
    4: 8000,
    5: 15000
}

TYPE_PRICE = {
    "hostel": 1000,
    "guest_house": 2000,
    "motel": 2500,
    "apartment": 3000,
    "hotel": 4000,
    "resort": 9000
}

SLOT_TIMES = {
    "Morning": "09:00 AM – 12:00 PM",
    "Lunch": "12:30 PM – 02:00 PM",
    "Afternoon": "02:30 PM – 05:00 PM",
    "Evening": "05:00 PM – 07:30 PM",
    "Dinner": "08:00 PM – 09:30 PM",
    "Additional": "07:30 PM – 08:30 PM"
}


def inr(value):
    return f"{SYMBOL}{value:,.0f}"


# =========================================================
# HELPERS
# =========================================================

ERRORS = []


def safe_call(function, *args, retries=3, **kwargs):

    for attempt in range(retries):

        try:
            result = function(*args, **kwargs)

            if result:
                return result

            ERRORS.append(
                f"{function.__name__}: attempt {attempt + 1} returned no results"
            )

        except Exception as e:

            print(f"{function.__name__} error: {e}")

            ERRORS.append(
                f"{function.__name__}: attempt {attempt + 1} failed ({e})"
            )

        if attempt < retries - 1:
            time.sleep(2 * (attempt + 1))

    return []


def timed_call(function, timeout_seconds, *args, **kwargs):
    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(function, *args, **kwargs)
    try:
        return future.result(timeout=timeout_seconds)
    except FuturesTimeoutError:
        ERRORS.append(
            f"{function.__name__}: timed out after {timeout_seconds} seconds"
        )
        return []
    except Exception as e:
        ERRORS.append(f"{function.__name__}: {e}")
        return []
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


def name_of(item):
    return str(item.get("name") or "Explore this place")


def maps_url(item):

    lat = item.get("latitude")
    lon = item.get("longitude")

    if lat is not None and lon is not None:
        query = f"{lat},{lon}"

    else:
        query = f"{item.get('name', '')} {item.get('address', '')}".strip()

    if not query:
        return None

    return (
        "https://www.google.com/maps/search/?"
        + urlencode({"api": 1, "query": query})
    )


def journey_url(origin, destination):

    return (
        "https://www.google.com/maps/dir/?"
        + urlencode({
            "api": 1,
            "origin": origin,
            "destination": destination,
            "travelmode": "driving"
        })
    )


def geocode_place(place):
    known_places = {
        "chandigarh": (30.7333, 76.7794),
        "jammu": (32.7266, 74.8570),
        "manali": (32.2396, 77.1887),
        "jaipur": (26.9124, 75.7873),
        "delhi": (28.6139, 77.2090),
        "new delhi": (28.6139, 77.2090),
        "udaipur": (24.5854, 73.7125),
        "shimla": (31.1048, 77.1734),
        "goa": (15.2993, 74.1240),
        "mumbai": (19.0760, 72.8777),
        "bengaluru": (12.9716, 77.5946),
        "bangalore": (12.9716, 77.5946),
        "kolkata": (22.5726, 88.3639),
        "chennai": (13.0827, 80.2707),
        "hyderabad": (17.3850, 78.4867),
        "pune": (18.5204, 73.8567),
        "amritsar": (31.6340, 74.8723),
        "varanasi": (25.3176, 82.9739),
        "agra": (27.1767, 78.0081),
        "jodhpur": (26.2389, 73.0243),
        "rishikesh": (30.0869, 78.2676)
    }

    key = str(place).strip().lower()
    if key in known_places:
        return known_places[key]

    try:
        response = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": place, "count": 1, "language": "en", "format": "json"},
            timeout=8
        )
        response.raise_for_status()
        results = response.json().get("results", [])
        if results:
            return (
                float(results[0]["latitude"]),
                float(results[0]["longitude"])
            )
    except Exception:
        pass

    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": place, "format": "json", "limit": 1},
            headers={
                "User-Agent": "RoamAITravelPlanner/1.0 (travel planning app)"
            },
            timeout=10
        )
        response.raise_for_status()
        results = response.json()
        if not results:
            return None
        return (
            float(results[0]["lat"]),
            float(results[0]["lon"])
        )
    except Exception as e:
        print(f"Geocoding error for {place}: {e}")
        return None


def format_duration(total_minutes):
    total_minutes = int(round(float(total_minutes or 0)))
    hours, minutes = divmod(total_minutes, 60)
    if hours and minutes:
        return f"{hours} hr {minutes} min"
    if hours:
        return f"{hours} hr"
    return f"{minutes} min"


def transport_options(origin, destination, travelers):
    origin_location = geocode_place(origin)
    destination_location = geocode_place(destination)

    if not origin_location or not destination_location:
        return [], None

    distance = calculate_distance_km(
        origin_location,
        destination_location
    )

    if distance <= 0:
        return [], distance

    options = []
    mode_details = {
        "bus": ("Bus", "National / state bus"),
        "train": ("Train", "Railway booking"),
        "car": ("Self-drive car", "Fuel + toll estimate"),
        "taxi": ("Taxi / cab", "Private road journey"),
        "flight": ("Flight", "Airport route")
    }

    comparisons = compare_transport_modes(distance, travelers)
    for comparison in comparisons:
        mode = comparison["transport_mode"]

        if mode == "flight" and distance < 500:
            continue
        if mode == "train" and distance > 1800:
            continue

        timing = estimate_travel_time(distance, mode)
        if not timing:
            continue

        label, description = mode_details.get(
            mode,
            (mode.title(), "Travel option")
        )

        options.append({
            "mode": mode,
            "label": label,
            "description": description,
            "fare": comparison["estimated_total_cost"],
            "fare_per_person": (
                comparison["estimated_total_cost"] / travelers
                if mode not in ("car", "taxi")
                else comparison["estimated_total_cost"]
            ),
            "duration": format_duration(timing["total_minutes"]),
            "distance": round(distance, 0)
        })

    return options, round(distance, 0)


def calculate_distance_km(origin_location, destination_location):
    try:
        return geodesic(origin_location, destination_location).kilometers
    except Exception:
        return 0


def valid(url):
    return bool(url) and str(url).startswith(("http://", "https://"))


def link(label, url):

    if valid(url):
        return (
            f"<a href='{escape(str(url))}' "
            f"target='_blank' rel='noopener'>{label}</a>"
        )

    return ""


def tickets(items, lines, links=None, badge_first=False):

    cards = []

    for i, item in enumerate(items):

        info = "".join(
            f"<small>{escape(str(x))}</small>"
            for x in lines(item) if x
        )

        pairs = links(item) if links else [
            ("View on map", maps_url(item))
        ]

        stub = "".join(
            link(label, url)
            for label, url in pairs
        )

        badge = (
            "<span class='badge'>Best match</span><br>"
            if badge_first and i == 0 else ""
        )

        cards.append(
            f"<div class='ticket'>"
            f"<div class='body'>"
            f"{badge}"
            f"<h4>{escape(name_of(item))}</h4>"
            f"{info}"
            f"</div>"
            f"<div class='stub'>{stub}</div>"
            f"</div>"
        )

    st.markdown(
        f"<div class='grid'>{''.join(cards)}</div>",
        unsafe_allow_html=True
    )


def hours(item):

    value = str(item.get("opening_hours") or "").strip()
    if not value or value.lower() in {"not available", "unavailable", "n/a", "unknown", "none"}:
        return None
    return f"Hours: {value}"


def booking_links(hotel, city, travelers, rooms):

    name = name_of(hotel)

    booking = (
        "https://www.booking.com/searchresults.html?"
        + urlencode({
            "ss": f"{name} {city}",
            "group_adults": travelers,
            "no_rooms": rooms
        })
    )

    google = (
        "https://www.google.com/travel/hotels/"
        + quote(f"{name} {city}")
    )

    return [
        ("Book on Booking.com", booking),
        ("Google Hotels", google),
        ("Map", maps_url(hotel)),
        ("Website", hotel.get("website"))
    ]


REAL_HOTEL_FALLBACKS = {
    "manali": [
        {
            "name": "Hotel Snowflake",
            "type": "hotel",
            "address": "Log Huts Area, Manali",
            "latitude": 32.2510,
            "longitude": 77.1915,
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Apple Country Resort",
            "type": "resort",
            "address": "Prini, Manali",
            "latitude": 32.2550,
            "longitude": 77.1930,
            "stars": "Not available",
            "website": "https://www.applecountryresorts.com/",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "The Himalayan",
            "type": "resort",
            "address": "Hadimba Road, Manali",
            "latitude": 32.2430,
            "longitude": 77.1840,
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "The Manu Allaya",
            "type": "hotel",
            "address": "Log Huts Area, Old Manali",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Span Resort & Spa",
            "type": "resort",
            "address": "Kullu–Naggar Road, Manali",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Baragarh Resort & Spa",
            "type": "resort",
            "address": "Kullu–Manali Highway",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Sterling Manali",
            "type": "hotel",
            "address": "Prini, Manali",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Sarthak Resorts",
            "type": "resort",
            "address": "Log Huts Road, Manali",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "The Highland Park",
            "type": "hotel",
            "address": "Aleo, Manali",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Orchard Greens",
            "type": "hotel",
            "address": "Old Manali",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Negi's Nest",
            "type": "guest_house",
            "address": "Manu Temple Road, Old Manali",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Old Manali Cottages",
            "type": "guest_house",
            "address": "Old Manali",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        }
    ],
    "jaipur": [
        {
            "name": "Hotel Pearl Palace",
            "type": "hotel",
            "address": "Hathroi, Jaipur",
            "stars": "Not available",
            "website": "https://www.pearlpalaceheritage.com/",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        }
    ],
    "amritsar": [
        {
            "name": "Hyatt Regency Amritsar",
            "type": "hotel",
            "address": "Adjoining Celebration Mall, Amritsar",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Ramada by Wyndham Amritsar",
            "type": "hotel",
            "address": "District Shopping Complex, Amritsar",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Radisson Blu Hotel Amritsar",
            "type": "hotel",
            "address": "Airport Road, Amritsar",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Holiday Inn Amritsar Ranjit Avenue",
            "type": "hotel",
            "address": "Ranjit Avenue, Amritsar",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Ranjit Svaasa",
            "type": "hotel",
            "address": "Green Avenue, Amritsar",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        }
    ],
    "shimla": [
        {
            "name": "The Oberoi Cecil",
            "type": "hotel",
            "address": "Chaura Maidan, Shimla",
            "stars": "Not available",
            "website": "https://www.oberoihotels.com/hotels-in-shimla-cedar/",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Clarkes Hotel",
            "type": "hotel",
            "address": "The Mall, Shimla",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Wildflower Hall",
            "type": "resort",
            "address": "Mashobra, Shimla",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Hotel Willow Banks",
            "type": "hotel",
            "address": "The Mall, Shimla",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Hotel Combermere",
            "type": "hotel",
            "address": "The Mall, Shimla",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Radisson Hotel Shimla",
            "type": "hotel",
            "address": "Goodwood Estate, Shimla",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        }
    ],
    "jammu": [
        {
            "name": "Vivanta Jammu",
            "type": "hotel",
            "address": "Near Jammu University, Jammu",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Hotel KC Residency",
            "type": "hotel",
            "address": "Sainik Colony, Jammu",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Radisson Blu Jammu",
            "type": "hotel",
            "address": "Jammu",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "The One Jammu",
            "type": "hotel",
            "address": "Jammu",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Le Roi Jammu",
            "type": "hotel",
            "address": "Railway Road, Jammu",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        },
        {
            "name": "Hotel Asia Jammu",
            "type": "hotel",
            "address": "Residency Road, Jammu",
            "stars": "Not available",
            "website": "",
            "price": None,
            "rating": None,
            "source": "Named hotel fallback"
        }
    ]
}


REAL_RESTAURANT_FALLBACKS = {
    "manali": [
        {"name": "Johnson's Cafe", "category": "cafe", "cuisine": "continental;indian", "city": "Manali", "address": "Circuit House Road, Manali", "latitude": 32.2456, "longitude": 77.1889, "opening_hours": "09:00-23:00", "vegetarian": True, "vegan": False, "distance_km": 0.4, "source": "Curated local restaurant"},
        {"name": "Cafe 1947", "category": "cafe", "cuisine": "italian;indian", "city": "Manali", "address": "Old Manali, Near Nehru Kund Bridge", "latitude": 32.2569, "longitude": 77.1841, "opening_hours": "12:00-23:00", "vegetarian": True, "vegan": True, "distance_km": 1.6, "source": "Curated local restaurant"},
        {"name": "The Lazy Dog Lounge", "category": "restaurant", "cuisine": "asian;indian;continental", "city": "Manali", "address": "Manu Temple Road, Old Manali", "latitude": 32.2557, "longitude": 77.1829, "opening_hours": "11:00-23:30", "vegetarian": True, "vegan": False, "distance_km": 1.5, "source": "Curated local restaurant"},
        {"name": "Dylan's Toasted & Roasted Coffee House", "category": "cafe", "cuisine": "coffee_shop;bakery", "city": "Manali", "address": "Old Manali Road, Manali", "latitude": 32.2562, "longitude": 77.1818, "opening_hours": "08:30-21:30", "vegetarian": True, "vegan": True, "distance_km": 1.6, "source": "Curated local restaurant"},
        {"name": "Chopsticks Restaurant", "category": "restaurant", "cuisine": "tibetan;chinese;indian", "city": "Manali", "address": "The Mall Road, Manali", "latitude": 32.2432, "longitude": 77.1892, "opening_hours": "11:00-22:30", "vegetarian": True, "vegan": False, "distance_km": 0.3, "source": "Curated local restaurant"},
        {"name": "Sher-e-Punjab", "category": "restaurant", "cuisine": "north_indian;punjabi", "city": "Manali", "address": "The Mall, Model Town, Manali", "latitude": 32.2435, "longitude": 77.1890, "opening_hours": "11:00-23:00", "vegetarian": True, "vegan": False, "distance_km": 0.3, "source": "Curated local restaurant"},
        {"name": "Drifters' Cafe", "category": "cafe", "cuisine": "continental;indian", "city": "Manali", "address": "Manu Temple Road, Old Manali", "latitude": 32.2550, "longitude": 77.1810, "opening_hours": "09:00-22:30", "vegetarian": True, "vegan": True, "distance_km": 1.5, "source": "Curated local restaurant"},
        {"name": "Il Forno", "category": "restaurant", "cuisine": "italian;pizza", "city": "Manali", "address": "Hadimba Temple Road, Manali", "latitude": 32.2478, "longitude": 77.1823, "opening_hours": "12:00-22:30", "vegetarian": True, "vegan": False, "distance_km": 0.9, "source": "Curated local restaurant"},
    ],
    "jaipur": [
        {"name": "Laxmi Mishthan Bhandar (LMB)", "category": "restaurant", "cuisine": "rajasthani;indian", "city": "Jaipur", "address": "Johari Bazaar, Jaipur", "latitude": 26.9196, "longitude": 75.8266, "opening_hours": "08:00-23:00", "vegetarian": True, "vegan": False, "distance_km": 2.4, "source": "Curated local restaurant"},
        {"name": "Peacock Rooftop Restaurant", "category": "restaurant", "cuisine": "indian;continental", "city": "Jaipur", "address": "Hathroi Fort, Hari Kishan Somani Marg, Jaipur", "latitude": 26.9158, "longitude": 75.7985, "opening_hours": "07:30-23:00", "vegetarian": True, "vegan": False, "distance_km": 0.9, "source": "Curated local restaurant"},
        {"name": "Handi Restaurant", "category": "restaurant", "cuisine": "north_indian;mughlai", "city": "Jaipur", "address": "MI Road, Jaipur", "latitude": 26.9154, "longitude": 75.8056, "opening_hours": "12:00-23:30", "vegetarian": True, "vegan": False, "distance_km": 1.2, "source": "Curated local restaurant"},
        {"name": "Spice Court", "category": "restaurant", "cuisine": "rajasthani;indian", "city": "Jaipur", "address": "Achrol House, Civil Lines, Jaipur", "latitude": 26.9062, "longitude": 75.7873, "opening_hours": "12:00-23:00", "vegetarian": True, "vegan": False, "distance_km": 0.7, "source": "Curated local restaurant"},
    ],
    "goa": [
        {"name": "Souza Lobo", "category": "restaurant", "cuisine": "goan;seafood", "city": "Goa", "address": "Calangute Beach, North Goa", "latitude": 15.5439, "longitude": 73.7553, "opening_hours": "12:00-23:30", "vegetarian": True, "vegan": False, "distance_km": 2.1, "source": "Curated local restaurant"},
        {"name": "Britto's", "category": "restaurant", "cuisine": "goan;seafood;continental", "city": "Goa", "address": "Baga Beach, North Goa", "latitude": 15.5553, "longitude": 73.7517, "opening_hours": "08:30-23:30", "vegetarian": True, "vegan": False, "distance_km": 2.5, "source": "Curated local restaurant"},
        {"name": "Mum's Kitchen", "category": "restaurant", "cuisine": "goan;indian", "city": "Goa", "address": "DB Marg, Panaji, Goa", "latitude": 15.4859, "longitude": 73.8108, "opening_hours": "11:00-23:00", "vegetarian": True, "vegan": False, "distance_km": 1.4, "source": "Curated local restaurant"},
        {"name": "Martin's Corner", "category": "restaurant", "cuisine": "goan;seafood", "city": "Goa", "address": "Betalbatim, South Goa", "latitude": 15.2974, "longitude": 73.9178, "opening_hours": "11:30-23:30", "vegetarian": True, "vegan": False, "distance_km": 3.0, "source": "Curated local restaurant"},
    ],
    "amritsar": [
        {"name": "Kesar Da Dhaba", "category": "restaurant", "cuisine": "punjabi;north_indian", "city": "Amritsar", "address": "Chowk Passian, Near Telephone Exchange, Amritsar", "latitude": 31.6177, "longitude": 74.8722, "opening_hours": "12:30-23:00", "vegetarian": True, "vegan": False, "distance_km": 1.2, "source": "Curated local restaurant"},
        {"name": "Bharawan Da Dhaba", "category": "restaurant", "cuisine": "punjabi;indian", "city": "Amritsar", "address": "Near Town Hall, Amritsar", "latitude": 31.6238, "longitude": 74.8772, "opening_hours": "08:00-23:30", "vegetarian": True, "vegan": False, "distance_km": 0.9, "source": "Curated local restaurant"},
        {"name": "Kulcha Land", "category": "restaurant", "cuisine": "punjabi;street_food", "city": "Amritsar", "address": "District Shopping Complex, Ranjit Avenue, Amritsar", "latitude": 31.6524, "longitude": 74.8615, "opening_hours": "10:00-22:30", "vegetarian": True, "vegan": False, "distance_km": 2.1, "source": "Curated local restaurant"},
        {"name": "Brothers' Dhaba", "category": "restaurant", "cuisine": "punjabi;indian", "city": "Amritsar", "address": "Town Hall, Amritsar", "latitude": 31.6240, "longitude": 74.8768, "opening_hours": "08:00-23:30", "vegetarian": True, "vegan": False, "distance_km": 0.9, "source": "Curated local restaurant"},
    ],
    "shimla": [
        {"name": "Wake & Bake Cafe", "category": "cafe", "cuisine": "continental;indian;bakery", "city": "Shimla", "address": "34/1 The Mall, Shimla", "latitude": 31.1044, "longitude": 77.1718, "opening_hours": "09:00-22:00", "vegetarian": True, "vegan": False, "distance_km": 0.3, "source": "Curated local restaurant"},
        {"name": "Cafe Simla Times", "category": "restaurant", "cuisine": "italian;indian;continental", "city": "Shimla", "address": "Willow Banks Hotel, The Mall, Shimla", "latitude": 31.1041, "longitude": 77.1770, "opening_hours": "12:00-23:00", "vegetarian": True, "vegan": False, "distance_km": 0.4, "source": "Curated local restaurant"},
        {"name": "Indian Coffee House", "category": "cafe", "cuisine": "south_indian;coffee_shop", "city": "Shimla", "address": "The Mall, Shimla", "latitude": 31.1047, "longitude": 77.1711, "opening_hours": "08:00-21:00", "vegetarian": True, "vegan": False, "distance_km": 0.3, "source": "Curated local restaurant"},
        {"name": "Himachali Rasoi", "category": "restaurant", "cuisine": "himachali;indian", "city": "Shimla", "address": "Middle Bazaar, Shimla", "latitude": 31.1038, "longitude": 77.1725, "opening_hours": "11:30-22:00", "vegetarian": True, "vegan": False, "distance_km": 0.2, "source": "Curated local restaurant"},
    ],
    "udaipur": [
        {"name": "Ambrai Restaurant", "category": "restaurant", "cuisine": "rajasthani;north_indian", "city": "Udaipur", "address": "Amet Haveli, Ambapol, Udaipur", "latitude": 24.5784, "longitude": 73.6805, "opening_hours": "12:00-23:00", "vegetarian": True, "vegan": False, "distance_km": 1.1, "source": "Curated local restaurant"},
        {"name": "Upre by 1559 AD", "category": "restaurant", "cuisine": "rajasthani;indian;continental", "city": "Udaipur", "address": "Lake Pichola Hotel, Udaipur", "latitude": 24.5776, "longitude": 73.6797, "opening_hours": "12:30-23:00", "vegetarian": True, "vegan": False, "distance_km": 1.2, "source": "Curated local restaurant"},
        {"name": "Natraj Dining Hall", "category": "restaurant", "cuisine": "rajasthani;gujarati;indian", "city": "Udaipur", "address": "City Station Road, Udaipur", "latitude": 24.5729, "longitude": 73.6968, "opening_hours": "11:00-22:30", "vegetarian": True, "vegan": False, "distance_km": 1.4, "source": "Curated local restaurant"},
        {"name": "Jheel's Ginger Coffee Bar & Bakery", "category": "cafe", "cuisine": "cafe;italian;indian", "city": "Udaipur", "address": "Gangaur Ghat Marg, Udaipur", "latitude": 24.5797, "longitude": 73.6820, "opening_hours": "08:00-22:30", "vegetarian": True, "vegan": True, "distance_km": 1.0, "source": "Curated local restaurant"},
    ],
    "jammu": [
        {"name": "Pahalwan Di Hatti", "category": "restaurant", "cuisine": "dogra;north_indian", "city": "Jammu", "address": "Gandhi Nagar, Jammu", "latitude": 32.7073, "longitude": 74.8594, "opening_hours": "08:00-22:30", "vegetarian": True, "vegan": False, "distance_km": 1.8, "source": "Curated local restaurant"},
        {"name": "Khaana Khazana", "category": "restaurant", "cuisine": "north_indian;chinese", "city": "Jammu", "address": "Residency Road, Jammu", "latitude": 32.7289, "longitude": 74.8648, "opening_hours": "11:30-23:00", "vegetarian": True, "vegan": False, "distance_km": 0.6, "source": "Curated local restaurant"},
        {"name": "Zamindara Dhaba", "category": "restaurant", "cuisine": "punjabi;dogra", "city": "Jammu", "address": "Akhnoor Road, Jammu", "latitude": 32.7422, "longitude": 74.8355, "opening_hours": "11:00-23:00", "vegetarian": True, "vegan": False, "distance_km": 2.4, "source": "Curated local restaurant"},
        {"name": "Falak Revolving Restaurant", "category": "restaurant", "cuisine": "indian;continental", "city": "Jammu", "address": "Hotel KC Residency, Residency Road, Jammu", "latitude": 32.7280, "longitude": 74.8650, "opening_hours": "12:00-23:00", "vegetarian": True, "vegan": False, "distance_km": 0.5, "source": "Curated local restaurant"},
    ],
    "delhi": [
        {"name": "Karim's", "category": "restaurant", "cuisine": "mughlai;north_indian", "city": "Delhi", "address": "Gali Kababian, Jama Masjid, Old Delhi", "latitude": 28.6499, "longitude": 77.2335, "opening_hours": "09:00-23:30", "vegetarian": False, "vegan": False, "distance_km": 2.2, "source": "Curated local restaurant"},
        {"name": "Saravana Bhavan", "category": "restaurant", "cuisine": "south_indian", "city": "Delhi", "address": "Janpath, Connaught Place, New Delhi", "latitude": 28.6279, "longitude": 77.2194, "opening_hours": "08:00-23:00", "vegetarian": True, "vegan": True, "distance_km": 1.1, "source": "Curated local restaurant"},
        {"name": "Sagar Ratna", "category": "restaurant", "cuisine": "south_indian", "city": "Delhi", "address": "Connaught Place, New Delhi", "latitude": 28.6354, "longitude": 77.2204, "opening_hours": "08:00-23:00", "vegetarian": True, "vegan": True, "distance_km": 1.5, "source": "Curated local restaurant"},
        {"name": "Haldiram's", "category": "restaurant", "cuisine": "indian;street_food", "city": "Delhi", "address": "Chandni Chowk, Old Delhi", "latitude": 28.6562, "longitude": 77.2305, "opening_hours": "09:00-22:30", "vegetarian": True, "vegan": False, "distance_km": 2.5, "source": "Curated local restaurant"},
    ],
}


def make_generic_hotel_fallback(city):
    return [{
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
    }]


# =========================================================
# PLANNING LOGIC
# =========================================================

def allocation(budget, style):

    try:

        split = optimize_budget(
            float(budget),
            {"budget_style": style}
        )

        if (
            isinstance(split, dict)
            and "error" not in split
            and split.get("accommodation")
        ):
            return split

    except Exception as e:
        print("Budget error:", e)

    return {
        "accommodation": budget * 0.40,
        "food": budget * 0.25,
        "transport": budget * 0.15,
        "activities": budget * 0.15,
        "other": budget * 0.05
    }


def estimate_price(hotel):
    """Return (price_per_night_or_live_total, is_live_price)."""
    live_price = hotel.get("price")
    if live_price is not None:
        try:
            val = float(live_price)
            if val > 0:
                return val, hotel.get("source") == "Booking.com live search"
        except (TypeError, ValueError):
            pass

    stars_raw = str(hotel.get("stars") or "").strip()
    try:
        stars_num = int(float(stars_raw))
        if stars_num in STAR_PRICE:
            return float(STAR_PRICE[stars_num]), False
    except (TypeError, ValueError):
        pass

    prop_type = str(hotel.get("type") or "hotel").strip().lower()
    return float(TYPE_PRICE.get(prop_type, 3500)), False


def choose_hotels(hotels, nightly_cap, style, city, budget):

    if not hotels:
        return [], ""

    ranked = safe_call(
        recommend_hotels,
        hotels,
        {"budget": nightly_cap, "location": city},
        limit=len(hotels),
        retries=1
    ) or hotels

    enriched = []
    for h in ranked:
        est_price, is_live = estimate_price(h)
        enriched.append({**h, "est_price": est_price, "price_is_live": is_live})

    priced = [h for h in enriched if h["est_price"] is not None]
    fits = [h for h in priced if h["est_price"] <= nightly_cap]

    if not priced:
        return enriched[:12], ""

    if not fits:

        cheapest = sorted(
            priced,
            key=lambda h: h["est_price"]
        )[:6]

        return cheapest, ""

    if style == "budget":
        fits.sort(key=lambda h: h["est_price"])

    elif style == "luxury":
        fits.sort(key=lambda h: -h["est_price"])

    return fits[:12], ""


def make_itinerary(attractions, number_of_days, pace="balanced"):

    places = [
        x for x in attractions
        if x.get("name")
    ]

    located = [
        x for x in places
        if x.get("latitude") is not None
        and x.get("longitude") is not None
    ]

    others = [
        x for x in places
        if x not in located
    ]

    if len(located) > 1:

        try:

            located = optimize_route(located).get(
                "route",
                located
            )

        except Exception as e:
            print("Route error:", e)

    ordered = located + others

    if not ordered:
        return {}

    stops_per_day = {
        "relaxed": 2,
        "balanced": 3,
        "packed": 4
    }.get(pace, 3)

    total = min(len(ordered), number_of_days * stops_per_day)

    base, extra = divmod(
        total,
        number_of_days
    )

    plan = {}
    start = 0

    for day in range(number_of_days):

        count = base + (1 if day < extra else 0)

        chosen = ordered[
            start:start + count
        ]

        start += count

        slot_names = ["Morning", "Afternoon", "Evening"]
        if pace == "packed" and count > 3:
            slot_names.append("Additional")

        plan[f"Day {day + 1}"] = {
            slot: chosen[i] if i < len(chosen) else None
            for i, slot in enumerate(slot_names)
        }

    return plan


def make_meals(restaurants, number_of_days):

    places = [
        x for x in restaurants
        if x.get("name")
    ]

    if not places:
        return {}

    return {
        f"Day {d + 1}": {
            "Lunch": places[(2 * d) % len(places)],
            "Dinner": places[(2 * d + 1) % len(places)]
        }
        for d in range(number_of_days)
    }


def build_trip(
    start,
    city,
    days,
    travelers,
    budget,
    style,
    start_date=None,
    pace="balanced",
    interests=None
):

    ERRORS.clear()

    with st.spinner(
        f"Building your journey from {start} to {city}..."
    ):

        dest_coords = geocode_place(city)
        dest_lat, dest_lon = dest_coords if dest_coords else (None, None)

        executor = ThreadPoolExecutor(max_workers=5)

        hotels_future = executor.submit(
            search_hotels_any_destination,
            city,
            radius=10000,
            limit=30,
            checkin=start_date,
            checkout=(
                start_date + timedelta(days=max(1, days - 1))
                if isinstance(start_date, date)
                else None
            ),
            adults=travelers,
            rooms=math.ceil(travelers / 2),
            lat=dest_lat,
            lon=dest_lon
        )
        food_future = executor.submit(
            search_restaurants,
            city,
            radius=10000,
            limit=30,
            lat=dest_lat,
            lon=dest_lon
        )
        sights_future = executor.submit(
            search_attractions,
            city,
            radius=15000,
            limit=60,
            lat=dest_lat,
            lon=dest_lon
        )
        weather_future = executor.submit(get_weather, city)
        destination_future = executor.submit(get_destination_details, city)

        try:
            hotels = hotels_future.result(timeout=22)
        except FuturesTimeoutError:
            hotels = []
            ERRORS.append("Hotel search: timed out")
        except Exception as e:
            hotels = []
            ERRORS.append(f"Hotel search: {e}")

        destination_key = str(city).strip().lower()
        destination_fallback = REAL_HOTEL_FALLBACKS.get(
            destination_key,
            []
        )

        if (
            not hotels
            or (
                len(hotels) == 1
                and hotels[0].get("source") == "Live search fallback"
            )
        ):
            hotels = destination_fallback or make_generic_hotel_fallback(city)

        try:
            food = food_future.result(timeout=22)
        except FuturesTimeoutError:
            food = []
            ERRORS.append("Restaurant search: timed out")
        except Exception as e:
            food = []
            ERRORS.append(f"Restaurant search: {e}")

        if not food:
            food = list(REAL_RESTAURANT_FALLBACKS.get(destination_key, []))

        try:
            sights = sights_future.result(timeout=22)
        except FuturesTimeoutError:
            sights = []
            ERRORS.append("Attraction search: timed out")
        except Exception as e:
            sights = []
            ERRORS.append(f"Attraction search: {e}")

        try:
            weather = weather_future.result(timeout=10)
        except FuturesTimeoutError:
            weather = None
            ERRORS.append("Weather search: timed out")
        except Exception as e:
            weather = None
            ERRORS.append(f"Weather search: {e}")

        try:
            destination_info = destination_future.result(timeout=10)
        except Exception:
            destination_info = None

        executor.shutdown(wait=False, cancel_futures=True)

        interests = interests or []
        preferred_categories = []

        interest_map = {
            "Culture & history": ["museum", "historic", "monument", "attraction"],
            "Nature": ["park", "viewpoint", "nature"],
            "Adventure": ["zoo", "theme_park", "viewpoint"],
            "Family": ["zoo", "theme_park", "park", "museum"]
        }

        for interest in interests:
            preferred_categories.extend(interest_map.get(interest, []))

        all_sights = list(sights)
        stops_needed = days * {"relaxed": 2, "balanced": 3, "packed": 4}.get(pace, 3)
        if preferred_categories and sights:
            filtered_sights = []
            for category in preferred_categories:
                filtered_sights.extend(
                    filter_attractions_by_category(sights, category)
                )

            unique_sights = {}
            for sight in filtered_sights:
                unique_sights[str(sight.get("name", "")).lower()] = sight

            if unique_sights:
                prioritized = list(unique_sights.values())
                if len(prioritized) < stops_needed:
                    for sight in all_sights:
                        key = str(sight.get("name", "")).lower()
                        if key not in unique_sights:
                            prioritized.append(sight)
                            unique_sights[key] = sight
                sights = prioritized

        if sights:
            sights = safe_call(
                recommend_attractions,
                sights,
                {"category": preferred_categories, "location": city},
                limit=len(sights),
                retries=1
            ) or sights

        if all_sights:
            all_sights = safe_call(
                recommend_attractions,
                all_sights,
                {"category": preferred_categories, "location": city},
                limit=len(all_sights),
                retries=1
            ) or all_sights

        if food:
            food = safe_call(
                recommend_restaurants,
                food,
                {"location": city},
                limit=len(food),
                retries=1
            ) or food

        nights = max(1, days - 1)
        rooms = math.ceil(travelers / 2)

        split = allocation(budget, style)

        nightly_cap = (
            split["accommodation"]
            / nights
            / rooms
        )

        stays, note = choose_hotels(
            hotels,
            nightly_cap,
            style,
            city,
            budget
        )

        plan = make_itinerary(
            sights,
            days,
            pace
        )

        rich_plan = generate_itinerary(
            city,
            days,
            sights,
            travel_style=style.title(),
            starting_point=start,
            pace=pace
        )

        curated_meals = {}
        if rich_plan.get("itinerary"):
            rich_schedule = {}

            for day_data in rich_plan["itinerary"]:
                day_name = f"Day {day_data['day']}"
                day_slots = {}
                day_meal_suggestions = {}

                for activity in day_data["activities"]:
                    slot_name = activity.get("slot") or "Morning"
                    kind = activity.get("kind", "sight")
                    entry = {
                        "name": activity["name"],
                        "description": activity.get("description", ""),
                        "address": activity.get("address", ""),
                        "opening_hours": activity.get("opening_hours", ""),
                        "latitude": activity.get("latitude"),
                        "longitude": activity.get("longitude"),
                        "category": activity.get("category", ""),
                        "website": activity.get("website", ""),
                        "distance_km": activity.get("distance_km"),
                    }
                    if kind == "meal" or slot_name in ("Lunch", "Dinner"):
                        day_meal_suggestions[slot_name] = entry
                    else:
                        day_slots[slot_name] = entry

                if day_slots:
                    rich_schedule[day_name] = day_slots
                if day_meal_suggestions:
                    curated_meals[day_name] = day_meal_suggestions

            if rich_schedule:
                plan = rich_schedule

        meals = make_meals(
            food,
            days
        )
        for day_name, suggested in curated_meals.items():
            meals.setdefault(day_name, {})
            for meal_slot, meal_entry in suggested.items():
                meals[day_name].setdefault(meal_slot, meal_entry)

        for d in range(1, days + 1):
            day_name = f"Day {d}"
            meals.setdefault(day_name, {})
            meals[day_name].setdefault("Lunch", {
                "name": f"Local Lunch in {city}",
                "cuisine": "Regional speciality",
                "address": city,
                "opening_hours": ""
            })
            meals[day_name].setdefault("Dinner", {
                "name": f"Local Dinner in {city}",
                "cuisine": "Regional cuisine",
                "address": city,
                "opening_hours": ""
            })

        costs = STYLE_COSTS[style]

        stops = sum(
            1
            for d in plan.values()
            for x in d.values()
            if x
        )

        price = (
            stays[0]["est_price"]
            if stays and stays[0]["est_price"] is not None
            else 0
        )
        price_is_live = bool(stays and stays[0].get("price_is_live"))

        cost = {
            "Stay": (
                price
                if price > 0 and price_is_live
                else price * nights * rooms
                if price > 0
                else 0
            )
        }

        cost.update({
            "Food": (
                costs["meal"]
                * 2
                * days
                * travelers
            ),

            "Sightseeing": (
                costs["activity"]
                * stops
                * travelers
            ),

            "Local transport": (
                costs["transport"]
                * days
                * math.ceil(travelers / 3)
            )
        })

        travel_options, route_distance = transport_options(
            start,
            city,
            travelers
        )

        if travel_options:
            cheapest = min(
                travel_options,
                key=lambda item: item["fare"]
            )
            cost["Intercity travel"] = cheapest["fare"]

    st.session_state.itinerary = plan

    st.session_state.trip = {

        "start": start,
        "city": city,
        "days": days,
        "travelers": travelers,
        "budget": budget,
        "style": style,
        "start_date": str(start_date) if start_date else "",
        "end_date": str(
            start_date + timedelta(days=days - 1)
        ) if start_date else "",
        "pace": pace,
        "interests": interests,

        "destination_info": destination_info,
        "hotels": stays,
        "hotel_note": note,

        "plan": plan,
        "meals": meals,

        "cost": cost,
        "budget_split": split,

        "rooms": rooms,
        "nights": nights,

        "weather": weather,
        "all_hotels": hotels,
        "all_restaurants": food,
        "all_attractions": all_sights,
        "travel_options": travel_options,
        "route_distance": route_distance,

        "errors": list(ERRORS)
    }


# =========================================================
# DAY-WISE ITINERARY DISPLAY
# =========================================================

def slot_row(label, title, lines, url):

    info = "".join(
        f"<small>{escape(str(x))}</small>"
        for x in lines if x
    )

    return (
        f"<div class='slot'>"
        f"<div class='when'>{label}</div>"
        f"<div>"
        f"<b>{escape(title)}</b>"
        f"{info}"
        f"{link('View on map', url)}"
        f"</div>"
        f"</div>"
    )


def day_html(day, trip, index):

    slots = trip["plan"].get(day, {})
    meals = trip["meals"].get(day, {})

    rows = []

    stay = (
        trip["hotels"][0]
        if trip["hotels"]
        else None
    )

    if index == 0 and stay:

        rows.append(
            slot_row(
                "Check-in",
                f"Settle in at {name_of(stay)}",
                [stay.get("address")],
                maps_url(stay)
            )
        )

    for slot in [
        "Morning",
        "Lunch",
        "Afternoon",
        "Evening",
        "Dinner",
        "Additional"
    ]:

        item = (
            meals.get(slot) or slots.get(slot)
            if slot in ("Lunch", "Dinner")
            else slots.get(slot)
        )

        if item:

            if slot in ("Lunch", "Dinner"):
                raw_cuisine = str(item.get("cuisine") or "").strip()
                if raw_cuisine.lower() in {"", "not specified", "not available", "unknown", "none"}:
                    detail_line = None
                else:
                    detail_line = raw_cuisine.replace(";", ", ").replace("_", " ").title()
            else:
                raw_desc = str(item.get("description") or "").strip()
                detail_line = raw_desc or None

            rows.append(
                slot_row(
                    f"{slot} · {SLOT_TIMES[slot]}",
                    name_of(item),
                    [
                        detail_line,
                        item.get("address"),
                        hours(item)
                    ],
                    maps_url(item)
                )
            )

        elif slot in (
            "Morning",
            "Afternoon",
            "Evening"
        ):

            rows.append(
                slot_row(
                    f"{slot} · {SLOT_TIMES[slot]}",
                    "Free time",
                    [
                        "Relax, shop or explore on your own."
                    ],
                    None
                )
            )

    if index == trip["days"] - 1 and trip["days"] > 1:

        rows.append(
            slot_row(
                "Departure",
                "Check out and travel onward",
                [
                    "Keep buffer time for your transport."
                ],
                None
            )
        )

    theme = (
        "Arrival and first sights"
        if index == 0
        else (
            "Final day"
            if index == trip["days"] - 1
            else "Explore"
        )
    )

    return (
        f"<div class='day'>"
        f"<div class='dayhead'>"
        f"{escape(day)}"
        f"<span>{theme}</span>"
        f"</div>"
        f"{''.join(rows)}"
        f"</div>"
    )


# =========================================================
# HEADER AND HERO
# =========================================================

st.markdown(
    "<div class='topbar'>"
    "<div class='logo'>Roam<span>AI</span></div>"
    "<div class='tag'>Travel, thoughtfully planned</div>"
    "</div>",
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class='hero'>
        <h1>Your trip, planned day by day.</h1>
        <p>
            Tell us where your journey starts, where you want to go
            and what you'd like to spend. We'll help plan your trip
            with sights, food and hotels.
        </p>
    </div>
    """,
    unsafe_allow_html=True
)


# =========================================================
# TRIP PLANNER FORM
# =========================================================

with st.container(key="search"):

    with st.form("planner"):

        st.subheader("Plan your next journey")

        c1, c2 = st.columns(2)

        start_in = c1.text_input(
            "Starting point",
            placeholder="Where are you starting from? e.g. Delhi"
        )

        city_in = c2.text_input(
            "Destination",
            placeholder="Where do you want to go? e.g. Udaipur"
        )

        budget_in = st.number_input(
            f"Total budget ({SYMBOL})",
            min_value=1000.0,
            value=40000.0,
            step=1000.0
        )

        c3, c4, c5 = st.columns(3)

        travelers_in = c3.number_input(
            "Travellers",
            1,
            20,
            2
        )

        start_date_in = c4.date_input(
            "Start date",
            value=date.today() + timedelta(days=7),
            min_value=date.today()
        )

        pace_in = c5.selectbox(
            "Trip pace",
            ["relaxed", "balanced", "packed"],
            index=1,
            format_func=str.title
        )

        c6, c7, c8 = st.columns(3)

        days_in = c6.number_input(
            "Number of days",
            1,
            14,
            5
        )

        style_in = c7.selectbox(
            "Travel style",
            ["budget", "standard", "luxury"],
            index=1,
            format_func=str.title
        )

        interests_in = c8.multiselect(
            "Interests",
            ["Culture & history", "Nature", "Adventure", "Family"],
            default=["Culture & history"]
        )

        submitted = st.form_submit_button(
            "Build my day-wise itinerary",
            use_container_width=True
        )


if submitted:

    if not start_in.strip():

        st.error(
            "Please enter your starting point."
        )

    elif not city_in.strip():

        st.error(
            "Please enter your destination."
        )

    elif start_in.strip().lower() == city_in.strip().lower():

        st.error(
            "Starting point and destination cannot be the same."
        )

    else:

        build_trip(
            start_in.strip(),
            city_in.strip(),
            int(days_in),
            int(travelers_in),
            float(budget_in),
            style_in,
            start_date=start_date_in,
            pace=pace_in,
            interests=interests_in
        )


# =========================================================
# SHARED UI SECTIONS
# =========================================================

def build_pdf_bytes(trip):
    """Generate PDF itinerary bytes for the active trip."""
    path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp:
            path = temp.name

        city = trip["city"]
        merged_itinerary = {}
        for day_name, slots in trip.get("plan", {}).items():
            day_entries = {}
            day_meals = trip.get("meals", {}).get(day_name, {})
            for slot in ["Morning", "Lunch", "Afternoon", "Evening", "Dinner", "Additional"]:
                item = day_meals.get(slot) or slots.get(slot) if slot in ("Lunch", "Dinner") else slots.get(slot)
                if item:
                    day_entries[slot] = item
            merged_itinerary[day_name] = day_entries

        stays = trip.get("hotels") or []
        details = {
            "origin": trip.get("start", ""),
            "destination": city,
            "days": len(trip.get("plan", {})),
            "travelers": trip.get("travelers", 1),
            "travel_style": trip.get("style", "standard"),
            "start_date": trip.get("start_date", ""),
            "end_date": trip.get("end_date", ""),
            "hotel": name_of(stays[0]) if stays else "",
        }

        budget_summary = {
            "total_budget": f"{CURRENCY} {float(trip.get('budget', 0)):,.0f}",
            **{
                k: f"{CURRENCY} {float(v):,.0f}"
                for k, v in trip.get("cost", {}).items()
            },
        }

        if generate_travel_pdf(path, details, merged_itinerary, budget_summary):
            with open(path, "rb") as file:
                return file.read()
    finally:
        if path and os.path.exists(path):
            os.remove(path)
    return None


def render_saved_trips_section(current_trip=None):
    """Render saved trips and favourite places management."""
    st.subheader("Saved trips")

    try:
        saved_trips = get_saved_trips()
    except Exception as e:
        saved_trips = []
        st.error(f"Could not read saved trips: {e}")

    if saved_trips:
        for saved in saved_trips:
            trip_id, _user_id, origin, destination, start_date_value, duration, \
                traveller_count, saved_budget, currency, itinerary_json, created_at = saved

            with st.expander(
                f"{origin} → {destination} · "
                f"{duration} days · {start_date_value or 'Date not set'}"
            ):
                st.caption(f"Saved {created_at}")
                st.write(
                    f"{traveller_count} travellers · "
                    f"{currency} {float(saved_budget):,.0f}"
                )

                load_col, delete_col = st.columns(2)

                if load_col.button("Load trip", key=f"load_trip_{trip_id}"):
                    try:
                        loaded = json.loads(itinerary_json)
                        st.session_state.trip = loaded
                        st.session_state.itinerary = loaded.get("plan", {})
                        st.rerun()
                    except Exception as e:
                        st.error(f"Could not load saved trip: {e}")

                if delete_col.button("Delete", key=f"delete_trip_{trip_id}"):
                    delete_trip(trip_id)
                    st.rerun()
    else:
        st.info("No saved trips yet.")

    st.divider()
    st.subheader("Favourite places")

    if current_trip:
        place_options = []
        for hotel in current_trip.get("all_hotels", []):
            place_options.append(f"Hotel: {name_of(hotel)}")
        for restaurant in current_trip.get("all_restaurants", []):
            place_options.append(f"Restaurant: {name_of(restaurant)}")
        for day in current_trip.get("plan", {}).values():
            for item in day.values():
                if item:
                    place_options.append(f"Sight: {name_of(item)}")

        place_options = list(dict.fromkeys(place_options))

        if place_options:
            selected_place = st.selectbox(
                "Choose a place",
                place_options
            )

            if st.button("Add to favourites"):
                category, place_name = selected_place.split(": ", 1)
                save_favourite(place_name, category)
                st.success(f"{place_name} added to favourites.")

    try:
        favourites = get_favourites()
    except Exception:
        favourites = []

    if favourites:
        for favourite in favourites:
            favourite_id, _user_id, place_name, category, created_at = favourite

            fav_col, remove_col = st.columns([4, 1])
            fav_col.write(f"**{place_name}** · {category}")

            if remove_col.button("Remove", key=f"remove_favourite_{favourite_id}"):
                delete_favourite(favourite_id)
                st.rerun()
    else:
        st.caption("No favourite places saved.")


# =========================================================
# LANDING CONTENT
# =========================================================

trip = st.session_state.trip

if not trip:
    st.markdown(
        """
        <div class='steps'>
            <div class='step'>
                <b>1. Personalised Day-by-Day Plans</b>
                <span>Curated & live sightseeing, restaurants, and local transport tailored to your pace and interests.</span>
            </div>
            <div class='step'>
                <b>2. Smart Budget & Currency Tools</b>
                <span>Accommodation, food, intercity transport estimates, expense tracking, and live currency conversion.</span>
            </div>
            <div class='step'>
                <b>3. Routes, Weather & PDF Export</b>
                <span>Optimized sightseeing order, 7-day forecasts, packing checklists, and printable PDF itineraries.</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    with st.expander("Saved trips & favourite places", expanded=False):
        render_saved_trips_section()


# =========================================================
# RESULTS
# =========================================================

if trip:

    start = trip["start"]
    city = trip["city"]

    days = trip["days"]
    travelers = trip["travelers"]

    budget = trip["budget"]
    style = trip["style"]

    total = sum(trip["cost"].values())
    diff = budget - total

    # -----------------------------------------------------
    # JOURNEY OVERVIEW
    # -----------------------------------------------------

    st.subheader(f"{start} → {city}")

    st.caption(
        f"{days} days · {travelers} traveller{'s' if travelers > 1 else ''} · "
        f"{style.title()} travel · {trip.get('pace', 'balanced').title()} pace"
    )

    destination_info = trip.get("destination_info") or {}
    if destination_info.get("description"):
        info_cols = st.columns([1, 3]) if destination_info.get("image") else [None, st.container()]
        if destination_info.get("image"):
            info_cols[0].image(destination_info["image"], use_container_width=True)
        with info_cols[1]:
            summary_text = destination_info["description"].split("\n")[0][:450]
            if len(destination_info["description"].split("\n")[0]) > 450:
                summary_text += "..."
            st.write(summary_text)
            if valid(destination_info.get("source_url")):
                st.caption(f"Destination overview via [Wikipedia]({destination_info['source_url']})")

    st.link_button(
        "VIEW COMPLETE JOURNEY ON GOOGLE MAPS ↗",
        journey_url(start, city),
        use_container_width=True
    )

    st.header(
        f"{days}-day itinerary for {city}"
    )

    st.caption(
        f"Starting from {start} · "
        f"{travelers} traveller{'s' if travelers > 1 else ''} · "
        f"{style.title()} style · "
        f"Budget {inr(budget)}"
    )

    # -----------------------------------------------------
    # COST SUMMARY
    # -----------------------------------------------------

    cost_columns = st.columns(len(trip["cost"]))

    for col, (label, value) in zip(
        cost_columns,
        trip["cost"].items()
    ):

        col.metric(
            label,
            "TBD" if label == "Stay" and value == 0 else inr(value)
        )

    if diff >= 0:

        st.markdown(
            f"""
            <div class='note ok'>
                Within budget. Estimated spend is {inr(total)},
                leaving about {inr(diff)} as buffer.
            </div>
            """,
            unsafe_allow_html=True
        )

    else:

        st.markdown(
            f"""
            <div class='note warn'>
                Estimated spend is {inr(total)},
                about {inr(-diff)} over your budget.
                Try fewer days or a lighter travel style.
            </div>
            """,
            unsafe_allow_html=True
        )

    st.caption(
        "Costs are planning estimates. "
        "Hotel availability and prices must be confirmed on the booking site. "
        "Intercity fares are estimates and depend on availability, season and operator."
    )

    save_col, export_col = st.columns([1, 3])

    if save_col.button("Save this trip", use_container_width=True):
        try:
            save_trip(
                trip["start"],
                city,
                trip.get("start_date", ""),
                days,
                travelers,
                budget,
                CURRENCY,
                trip,
                None
            )
            st.success("Trip saved to My Trips.")
        except Exception as e:
            st.error(f"Could not save the trip: {e}")

    with export_col:
        export_data = json.dumps(trip, indent=2, default=str)
        st.download_button(
            "Export itinerary (JSON)",
            export_data,
            file_name=f"RoamAI_{city.replace(' ', '_')}_itinerary.json",
            mime="application/json",
            use_container_width=True
        )

    tabs = st.tabs([
        "Day-wise plan",
        "Travel options",
        "Hotels",
        "Restaurants",
        "Attractions",
        "Weather",
        "Route map",
        "Budget",
        "Packing",
        "My trips",
        "Travel PDF"
    ])


    # =====================================================
    # TAB 1: DAY-WISE PLAN
    # =====================================================

    with tabs[0]:

        st.subheader("Your journey")

        st.markdown(
            f"**Starting point:** {escape(start)}  \n"
            f"**Destination:** {escape(city)}"
        )

        st.link_button(
            "GET DIRECTIONS FROM STARTING POINT ↗",
            journey_url(start, city)
        )

        st.divider()

        if trip["hotels"]:

            st.subheader("Where you'll stay")

            if trip["hotel_note"]:

                st.markdown(
                    f"""
                    <div class='note warn'>
                        {escape(trip['hotel_note'])}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            tickets(
                trip["hotels"],

                lambda h: [
                    h.get("address"),
                    (
                        f"Live price: {inr(h['est_price'])}"
                        if h.get("price_is_live") and h.get("est_price") is not None
                        else (
                            f"Est. rate: {inr(h['est_price'])} / night"
                            if h.get("est_price") is not None
                            else "Price unavailable — check booking site"
                        )
                    ),
                    (
                        f"{trip['rooms']} room(s) × "
                        f"{trip['nights']} night(s) (est. {inr(h['est_price'] * trip['rooms'] * trip['nights'])})"
                        if not h.get("price_is_live")
                        and h.get("est_price") is not None
                        else "Availability and final price confirmed on Booking.com"
                    )
                ],

                lambda h: booking_links(
                    h,
                    city,
                    travelers,
                    trip["rooms"]
                ),

                badge_first=True
            )

        else:

            st.markdown(
                "<div class='note warn'>"
                "No hotel listings came back. Search stays directly:"
                "</div>",
                unsafe_allow_html=True
            )

            st.link_button(
                "Search on Booking.com",

                "https://www.booking.com/searchresults.html?"
                + urlencode({
                    "ss": city,
                    "group_adults": travelers,
                    "no_rooms": trip["rooms"]
                })
            )

        st.divider()

        st.subheader("Your day-wise itinerary")

        if trip["plan"]:

            for i, day in enumerate(trip["plan"]):

                st.markdown(
                    day_html(day, trip, i),
                    unsafe_allow_html=True
                )

            st.caption(
                "Suggested schedule from public listings. "
                "Check opening hours and travel times before visiting."
            )

        else:

            st.warning(
                "No attractions came back. The data service may be busy. "
                "Try again shortly."
            )

    # =====================================================
    # TAB 2: TRAVEL OPTIONS
    # =====================================================

    with tabs[1]:

        st.subheader(
            f"How to reach {city} from {start}"
        )

        travel_options = trip.get("travel_options", [])

        if travel_options:

            if trip.get("route_distance"):
                st.caption(
                    f"Approximate route distance: "
                    f"{trip['route_distance']:,.0f} km "
                    "(straight-line estimate)"
                )

            option_rows = []

            for option in travel_options:

                if option["mode"] == "bus":
                    booking_url = (
                        "https://www.google.com/travel/buses?"
                        + urlencode({
                            "q": f"{start} to {city}"
                        })
                    )
                elif option["mode"] == "train":
                    booking_url = (
                        "https://www.irctc.co.in/nget/train-search"
                    )
                elif option["mode"] == "flight":
                    booking_url = (
                        "https://www.google.com/travel/flights?"
                        + urlencode({
                            "q": f"flights from {start} to {city}"
                        })
                    )
                else:
                    booking_url = journey_url(start, city)

                option_rows.append({
                    "Travel option": option["label"],
                    "Journey time": option["duration"],
                    "Fare per person": inr(option["fare_per_person"]),
                    "Estimated total": inr(option["fare"]),
                    "Details": option["description"]
                })

                st.markdown(
                    f"<div class='note ok'>"
                    f"<b>{escape(option['label'])}</b> · "
                    f"{escape(option['duration'])} · "
                    f"{escape(inr(option['fare_per_person']))} per person"
                    f"{link(' &nbsp; Check booking options ↗', booking_url)}"
                    f"<br><small>{escape(option['description'])}</small>"
                    f"</div>",
                    unsafe_allow_html=True
                )

            st.dataframe(
                pd.DataFrame(option_rows),
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Fares and journey times are planning estimates, not live "
                "ticket prices. Confirm availability and final fares with "
                "the operator."
            )

        else:

            st.info(
                "We could not calculate travel options for these places. "
                "Use the direct route link below."
            )

            st.link_button(
                "Open origin-to-destination route",
                journey_url(start, city),
                use_container_width=True
            )


    # =====================================================
    # TAB 3: HOTELS
    # =====================================================

    with tabs[2]:

        hotels = trip["all_hotels"]

        if hotels:

            types = sorted({
                str(x["type"])
                for x in hotels
                if x.get("type")
            })

            choice = st.selectbox(
                "Property type",
                ["All"] + types
            )

            shown = (
                hotels
                if choice == "All"
                else [
                    x for x in hotels
                    if str(x.get("type")) == choice
                ]
            )

            tickets(
                shown,

                lambda h: [
                    h.get("address", "Address unavailable"),

                    (
                        f"{h['distance_km']} km from centre"
                        if h.get("distance_km") is not None
                        else None
                    ),

                    (
                        f"Live price: {inr(h['price'])}"
                        if h.get("source") == "Booking.com live search"
                        and h.get("price") is not None
                        else f"Est. rate: {inr(estimate_price(h)[0])} / night"
                    ),

                    (
                        f"Rating: {h['rating']}/10"
                        if h.get("rating") is not None
                        else None
                    )
                ],

                lambda h: booking_links(
                    h,
                    city,
                    travelers,
                    trip["rooms"]
                )
            )

        else:

            st.markdown(
                """
                <div class='note warn'>
                    We couldn't load hotel listings for this search.
                    The free map-data service may be busy.
                </div>
                """,
                unsafe_allow_html=True
            )

            q = {
                "ss": city,
                "group_adults": travelers,
                "no_rooms": trip["rooms"]
            }

            a, b = st.columns(2)

            a.link_button(
                "Search hotels on Booking.com",

                "https://www.booking.com/searchresults.html?"
                + urlencode(q),

                use_container_width=True
            )

            b.link_button(
                "Search on Google Hotels",

                "https://www.google.com/travel/hotels/"
                + quote(city),

                use_container_width=True
            )

            if trip.get("errors"):

                with st.expander("Technical details"):

                    for line in trip["errors"]:
                        st.code(line)


    # =====================================================
    # TAB 4: RESTAURANTS
    # =====================================================

    with tabs[3]:

        restaurants = trip.get("all_restaurants", [])
        st.subheader(f"Restaurants & local food in {city}")

        if restaurants:
            cuisines = sorted({
                str(r.get("cuisine", "")).strip()
                for r in restaurants
                if r.get("cuisine") and r.get("cuisine") != "Not specified"
            })
            f1, f2, f3 = st.columns([2, 1, 1])
            cuisine_choice = f1.selectbox("Cuisine", ["All"] + cuisines, key="rest_cuisine")
            veg_only = f2.checkbox("Vegetarian friendly", key="rest_veg")
            vegan_only = f3.checkbox("Vegan friendly", key="rest_vegan")

            filtered_rest = [
                r for r in restaurants
                if (cuisine_choice == "All" or str(r.get("cuisine", "")).strip() == cuisine_choice)
                and (not veg_only or r.get("vegetarian"))
                and (not vegan_only or r.get("vegan"))
            ]

            if filtered_rest:
                def _rest_subtitle(r):
                    cat = str(r.get("category", "restaurant")).replace("_", " ").title()
                    cui = str(r.get("cuisine") or "").strip()
                    if cui and cui.lower() not in {"not specified", "not available", "unknown", "none"}:
                        return f"{cat} · {cui.replace(';', ', ').replace('_', ' ').title()}"
                    return cat

                tickets(
                    filtered_rest[:24],
                    lambda r: [
                        _rest_subtitle(r),
                        r.get("address"),
                        f"{r['distance_km']} km from centre" if r.get("distance_km") is not None else None,
                        hours(r),
                    ],
                    lambda r: [
                        ("View on map", maps_url(r)),
                        ("Website", r.get("website") if r.get("website") != "Not available" else None),
                    ],
                    badge_first=True
                )
            else:
                st.info("No restaurants match those filters. Try clearing a filter.")
        else:
            st.info(
                "Live restaurant listings were unavailable for this search. "
                "Check the Day-wise plan for local food ideas or search directly on Google Maps."
            )
            st.link_button(
                f"Search restaurants in {city} on Google Maps ↗",
                "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": f"restaurants in {city}"})
            )


    # =====================================================
    # TAB 5: ATTRACTIONS
    # =====================================================

    with tabs[4]:

        attractions = trip.get("all_attractions", [])
        st.subheader(f"Nearby attractions in {city}")

        if attractions:
            cats = sorted({
                str(a.get("category", "")).replace("_", " ").title()
                for a in attractions
                if a.get("category")
            })
            a1, a2 = st.columns([2, 1])
            cat_choice = a1.selectbox("Category", ["All"] + cats, key="attr_cat")
            max_dist = a2.slider("Max distance from centre (km)", 1, 20, 15, key="attr_dist")

            filtered_attr = [
                a for a in attractions
                if (cat_choice == "All" or str(a.get("category", "")).replace("_", " ").title() == cat_choice)
                and (a.get("distance_km") is None or float(a["distance_km"]) <= max_dist)
            ]

            if filtered_attr:
                tickets(
                    filtered_attr[:30],
                    lambda a: [
                        str(a.get("category", "attraction")).replace("_", " ").title(),
                        a.get("address") or None,
                        f"{a['distance_km']} km from centre" if a.get("distance_km") is not None else None,
                        hours(a) if a.get("opening_hours") != "Not available" else None,
                    ],
                    lambda a: [
                        ("View on map", maps_url(a)),
                        ("Website", a.get("website")),
                    ],
                    badge_first=True
                )
            else:
                st.info("No attractions match the selected category and distance.")
        else:
            st.info("No attraction listings came back for this search.")


    # =====================================================
    # TAB 6: WEATHER
    # =====================================================

    with tabs[5]:

        weather = trip["weather"] or {}

        now = weather.get(
            "current_weather",
            {}
        )

        if weather:

            metrics = [
                ("Temperature", "temperature_2m", "°C"),
                ("Feels like", "apparent_temperature", "°C"),
                ("Humidity", "relative_humidity_2m", "%"),
                ("Wind", "wind_speed_10m", " km/h")
            ]

            for col, (label, key, unit) in zip(
                st.columns(4),
                metrics
            ):

                col.metric(
                    label,
                    f"{now.get(key, '—')}{unit}"
                )

            st.info(
                get_weather_description(
                    now.get("weather_code")
                )
            )

            daily = weather.get(
                "daily_forecast"
            ) or {}

            if daily.get("time"):

                fields = {
                    "Date": "time",
                    "High °C": "temperature_2m_max",
                    "Low °C": "temperature_2m_min",
                    "Rain chance %": "precipitation_probability_max"
                }

                table = pd.DataFrame({
                    k: pd.Series(daily.get(v, []))
                    for k, v in fields.items()
                })

                st.line_chart(
                    table.set_index("Date")[
                        ["High °C", "Low °C"]
                    ]
                )

                st.dataframe(
                    table,
                    use_container_width=True,
                    hide_index=True
                )

            rain_chances = [x for x in daily.get("precipitation_probability_max", []) if x is not None]
            temperatures = [x for x in daily.get("temperature_2m_min", []) if x is not None]

            packing_notes = []

            if rain_chances and max(rain_chances) >= 60:
                packing_notes.append("Pack a compact umbrella and a waterproof layer.")

            if temperatures and min(temperatures) < 15:
                packing_notes.append("Bring warm layers for cool weather.")

            if (now.get("temperature_2m") or 20) >= 30:
                packing_notes.append("Use sun protection, light clothing and carry water.")

            if packing_notes:
                st.warning(" ".join(packing_notes))

        else:

            st.info(
                "Weather is not available right now."
            )


    # =====================================================
    # TAB 7: ROUTE MAP
    # =====================================================

    with tabs[6]:

        st.subheader("Your complete journey")

        st.markdown(
            f"""
            **Starting point:** {escape(start)}  
            **Destination:** {escape(city)}
            """
        )

        st.link_button(
            "OPEN START-TO-DESTINATION ROUTE ↗",
            journey_url(start, city),
            use_container_width=True
        )

        st.divider()

        st.subheader("Explore attractions in destination")

        stops = [
            x
            for d in trip["plan"].values()
            for x in d.values()
            if x
        ]

        points = [
            x for x in stops
            if x.get("latitude") is not None
            and x.get("longitude") is not None
        ][:25]

        if not points and trip.get("all_attractions"):
            points = [
                x for x in trip["all_attractions"]
                if x.get("latitude") is not None
                and x.get("longitude") is not None
            ][:15]

        if points:

            try:

                result = optimize_route(points)

                route = result.get(
                    "route",
                    points
                )

                st.metric(
                    "Approximate local sightseeing distance",
                    f"{result.get('total_distance_km', 0)} km"
                )

                if HAS_FOLIUM:
                    coords = [(float(p["latitude"]), float(p["longitude"])) for p in route]
                    center_lat = sum(c[0] for c in coords) / len(coords)
                    center_lon = sum(c[1] for c in coords) / len(coords)
                    route_map = folium.Map(location=[center_lat, center_lon], zoom_start=12)
                    folium.PolyLine(coords, color="#0b6e6e", weight=3.5, opacity=0.85).add_to(route_map)

                    for idx, stop_item in enumerate(route, 1):
                        folium.Marker(
                            location=[float(stop_item["latitude"]), float(stop_item["longitude"])],
                            popup=f"Stop {idx}: {name_of(stop_item)}",
                            tooltip=f"{idx}. {name_of(stop_item)}",
                            icon=folium.Icon(color="cadetblue", icon="info-sign")
                        ).add_to(route_map)

                    if trip["hotels"] and trip["hotels"][0].get("latitude") is not None:
                        stay = trip["hotels"][0]
                        folium.Marker(
                            location=[float(stay["latitude"]), float(stay["longitude"])],
                            popup=f"Stay: {name_of(stay)}",
                            tooltip=f"Stay: {name_of(stay)}",
                            icon=folium.Icon(color="red", icon="home")
                        ).add_to(route_map)

                    st_folium(route_map, width=None, height=440, returned_objects=[])
                else:
                    st.map(
                        pd.DataFrame(route)[
                            ["latitude", "longitude"]
                        ].astype(float)
                    )

                tickets(
                    [
                        {**x, "stop": i}
                        for i, x in enumerate(route, 1)
                    ],

                    lambda x: [
                        f"Stop {x['stop']}",
                        x.get("address") or None
                    ]
                )

                st.caption(
                    "Coordinate-based estimate, not road distance. "
                    "The starting-to-destination route opens in Google Maps."
                )

            except Exception as e:

                st.warning(
                    f"Route could not be generated: {e}"
                )

        else:

            st.info(
                "No mapped attractions to route."
            )


    # =====================================================
    # TAB 8: BUDGET
    # =====================================================

    with tabs[7]:

        st.subheader("Estimated cost breakdown")

        chart = pd.DataFrame({
            "Category": list(trip["cost"]),
            "Amount": list(trip["cost"].values())
        })

        st.bar_chart(
            chart.set_index("Category")
        )

        budget_split = trip.get("budget_split") or allocation(budget, style)
        if budget_split:
            st.subheader("Recommended budget allocation")
            alloc_items = [
                (k.title(), v)
                for k, v in budget_split.items()
                if k != "total_budget"
            ]
            for col, (label, val) in zip(st.columns(len(alloc_items)), alloc_items):
                col.metric(label, inr(val))

        st.divider()
        st.subheader("International currency converter")

        currency_options = ["USD", "EUR", "GBP", "AED", "SGD", "THB", "JPY", "AUD", "CAD"]
        conv_c1, conv_c2 = st.columns([2, 1])
        target_currency = conv_c1.selectbox(
            "Convert trip budget & estimates to",
            currency_options,
            key="target_currency"
        )
        custom_amount = conv_c2.number_input(
            f"Amount in {CURRENCY}",
            min_value=0.0,
            value=float(budget),
            step=1000.0,
            key="currency_amount"
        )

        if st.button("Convert currency", key="convert_currency_btn"):
            rate = get_exchange_rate(CURRENCY, target_currency)
            if rate is not None:
                converted_custom = round(custom_amount * rate, 2)
                converted_spend = round(total * rate, 2)
                m1, m2, m3 = st.columns(3)
                m1.metric("Exchange rate", f"1 {CURRENCY} = {rate:.4f} {target_currency}")
                m2.metric("Converted amount", f"{converted_custom:,.2f} {target_currency}")
                m3.metric("Estimated trip spend", f"{converted_spend:,.2f} {target_currency}")
            else:
                st.warning("Live exchange rate service is temporarily unavailable.")

        st.divider()
        st.subheader("Track your expenses")

        names = [
            "accommodation",
            "food",
            "transport",
            "activities",
            "miscellaneous"
        ]

        keys = [
            "accommodation",
            "food",
            "transport",
            "activities",
            "other"
        ]

        spent = {
            n: col.number_input(
                k.title(),
                min_value=0.0,
                step=500.0,
                key=f"expense_{k}"
            )

            for col, n, k in zip(
                st.columns(5),
                names,
                keys
            )
        }

        try:

            status = get_budget_status(
                float(budget),
                spent
            )

            for col, label, key in zip(
                st.columns(3),

                ["Budget", "Expenses", "Remaining"],

                [
                    "total_budget",
                    "total_expenses",
                    "remaining_budget"
                ]
            ):

                col.metric(
                    label,
                    f"{status[key]:,.0f} {CURRENCY}"
                )

            (
                st.success
                if status["within_budget"]
                else st.error
            )(status["message"])

        except Exception as e:

            st.warning(
                f"Expense calculation unavailable: {e}"
            )


    # =====================================================
    # TAB 9: PACKING
    # =====================================================

    with tabs[8]:

        st.subheader("Smart packing checklist")

        checklist = [
            "Passport / identity card",
            "Tickets and hotel confirmations",
            "Travel insurance details",
            "Phone charger and power bank",
            "Regular medicines",
            "Comfortable walking shoes",
            "Reusable water bottle",
            "Sunscreen and sunglasses",
            "Light jacket",
            "Toothbrush and toiletries"
        ]

        weather = trip["weather"] or {}
        now = weather.get("current_weather", {})
        daily = weather.get("daily_forecast") or {}
        rain_chances = [x for x in daily.get("precipitation_probability_max", []) if x is not None]
        minimums = [x for x in daily.get("temperature_2m_min", []) if x is not None]

        if rain_chances and max(rain_chances) >= 50:
            checklist.extend(["Umbrella", "Raincoat"])

        if minimums and min(minimums) < 15:
            checklist.extend(["Warm sweater", "Scarf"])

        if (now.get("temperature_2m") or 20) >= 30:
            checklist.extend(["Hat", "Cooling towels"])

        if trip["style"] == "luxury":
            checklist.append("Formal evening outfit")

        if travelers > 1:
            checklist.append("Travel documents for every traveller")

        checked = 0

        for index, item in enumerate(checklist):
            if st.checkbox(item, key=f"packing_{index}_{city}"):
                checked += 1

        st.progress(
            checked / len(checklist),
            text=f"{checked} of {len(checklist)} packed"
        )

        st.caption(
            "Checklist suggestions adjust to the forecast, trip style "
            "and number of travellers."
        )


    # =====================================================
    # TAB 10: MY TRIPS
    # =====================================================

    with tabs[9]:

        render_saved_trips_section(trip)


    # =====================================================
    # TAB 11: TRAVEL PDF
    # =====================================================

    with tabs[10]:

        st.subheader("Printable travel itinerary")
        st.write(
            "Download your complete day-by-day itinerary, stay details, and budget summary as a PDF."
        )

        try:
            pdf_bytes = build_pdf_bytes(trip)
            if pdf_bytes:
                st.download_button(
                    "Download travel PDF",
                    pdf_bytes,
                    file_name=f"RoamAI_{city.replace(' ', '_')}_Itinerary.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            else:
                st.error("PDF generation did not complete.")
        except Exception as e:
            st.error(f"PDF generation failed: {e}")


# =========================================================