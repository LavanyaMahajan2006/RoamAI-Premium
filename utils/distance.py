"""
RoamAI - Distance Calculator

Calculates geographical distances and estimated travel times.
"""

from geopy.distance import geodesic


def calculate_distance(lat1, lon1, lat2, lon2):
    """
    Calculate distance between two geographical coordinates.

    Returns distance in kilometres.
    """

    try:
        point1 = (float(lat1), float(lon1))
        point2 = (float(lat2), float(lon2))

        distance_km = geodesic(point1, point2).kilometers

        return {
            "kilometers": round(distance_km, 2),
            "miles": round(distance_km * 0.621371, 2)
        }

    except (ValueError, TypeError):
        return None


def estimate_travel_time(distance_km, transport_mode):
    """
    Estimate travel time based on average speed.

    These are illustrative averages, not live traffic estimates.
    """

    average_speeds = {
        "car": 60,
        "bus": 45,
        "train": 80,
        "flight": 700,
        "taxi": 40,
        "bicycle": 15,
        "walking": 5
    }

    try:
        distance_km = float(distance_km)
        mode = transport_mode.lower().strip()

        if distance_km < 0:
            return None

        if mode not in average_speeds:
            return None

        speed = average_speeds[mode]

        travel_hours = distance_km / speed

        hours = int(travel_hours)
        minutes = round((travel_hours - hours) * 60)

        if minutes == 60:
            hours += 1
            minutes = 0

        return {
            "transport_mode": mode,
            "distance_km": round(distance_km, 2),
            "estimated_hours": hours,
            "estimated_minutes": minutes,
            "total_minutes": round(travel_hours * 60)
        }

    except (ValueError, TypeError):
        return None


def calculate_route_distance(locations):
    """
    Calculate the total straight-line distance between
    consecutive geographical locations.

    Each location must contain latitude and longitude.
    """

    if len(locations) < 2:
        return 0

    total_distance = 0

    for index in range(len(locations) - 1):

        current = locations[index]
        next_location = locations[index + 1]

        distance = calculate_distance(
            current["latitude"],
            current["longitude"],
            next_location["latitude"],
            next_location["longitude"]
        )

        if distance is None:
            return None

        total_distance += distance["kilometers"]

    return round(total_distance, 2)