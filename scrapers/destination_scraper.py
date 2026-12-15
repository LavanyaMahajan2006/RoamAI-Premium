"""
RoamAI - Worldwide Destination Scraper

Collects destination information using Wikimedia's public APIs.
No AI API key is required.
"""

import requests
from urllib.parse import quote

WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"

HEADERS = {
    "User-Agent": "RoamAITravelPlanner/1.0 (travel research application)"
}


def search_destinations(query, limit=10):
    """
    Search Wikipedia for destinations worldwide.
    """

    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrlimit": limit,
        "prop": "pageimages|extracts|coordinates",
        "exintro": True,
        "explaintext": True,
        "piprop": "thumbnail",
        "pithumbsize": 600,
        "format": "json"
    }

    try:
        response = requests.get(
            WIKIPEDIA_API,
            params=params,
            headers=HEADERS,
            timeout=15
        )

        response.raise_for_status()
        data = response.json()

        destinations = []

        pages = data.get("query", {}).get("pages", {})

        for page in pages.values():

            coordinates = page.get("coordinates", [])

            latitude = None
            longitude = None

            if coordinates:
                latitude = coordinates[0].get("lat")
                longitude = coordinates[0].get("lon")

            destinations.append({
                "name": page.get("title", ""),
                "description": page.get("extract", ""),
                "latitude": latitude,
                "longitude": longitude,
                "image": page.get("thumbnail", {}).get("source"),
                "source": "Wikipedia",
                "source_url": (
                    "https://en.wikipedia.org/wiki/"
                    + quote(page.get("title", "").replace(" ", "_"))
                )
            })

        return destinations

    except requests.RequestException as error:
        print(f"Destination scraper error: {error}")
        return []


def get_destination_details(destination_name):
    """
    Fetch detailed information about a specific destination.
    """

    results = search_destinations(destination_name, limit=5)

    if not results:
        return None

    # Prefer an exact title match
    for destination in results:
        if destination["name"].lower() == destination_name.lower():
            return destination

    return results[0]


def get_popular_destinations():
    """
    Fetch a sample collection of popular worldwide destinations.
    """

    popular_places = [
        "Paris",
        "London",
        "New York City",
        "Tokyo",
        "Dubai",
        "Rome",
        "Singapore",
        "Bali",
        "Barcelona",
        "Sydney",
        "Bangkok",
        "Istanbul",
        "Cairo",
        "Cape Town",
        "Toronto"
    ]

    destinations = []

    for place in popular_places:
        result = get_destination_details(place)

        if result:
            destinations.append(result)

    return destinations