"""
RoamAI - Route Optimizer

Uses the Nearest Neighbour algorithm to arrange destinations
in an efficient visiting order.
"""

from geopy.distance import geodesic


def calculate_distance(location1, location2):
    """
    Calculate distance between two coordinates in kilometers.

    Coordinates format: (latitude, longitude)
    """

    return round(geodesic(location1, location2).kilometers, 2)


def optimize_route(locations, start_location=None):
    """
    Arrange locations using the Nearest Neighbour algorithm.

    Args:
        locations: List of dictionaries containing name, latitude,
                   and longitude.
        start_location: Optional starting coordinate tuple.

    Returns:
        Optimized route and estimated total distance.
    """

    if not locations:
        return {
            "route": [],
            "total_distance_km": 0
        }

    remaining = locations.copy()
    route = []
    total_distance = 0

    # Choose starting point
    if start_location is None:
        current_location = (
            float(remaining[0]["latitude"]),
            float(remaining[0]["longitude"])
        )
    else:
        current_location = start_location

    while remaining:

        nearest = min(
            remaining,
            key=lambda item: calculate_distance(
                current_location,
                (
                    float(item["latitude"]),
                    float(item["longitude"])
                )
            )
        )

        nearest_coordinates = (
            float(nearest["latitude"]),
            float(nearest["longitude"])
        )

        distance = calculate_distance(
            current_location,
            nearest_coordinates
        )

        total_distance += distance
        route.append(nearest)

        current_location = nearest_coordinates
        remaining.remove(nearest)

    return {
        "route": route,
        "total_distance_km": round(total_distance, 2)
    }