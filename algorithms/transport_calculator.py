"""
RoamAI - Transport Cost Calculator

Estimates transportation costs based on distance and transport mode.
"""

# Illustrative rates per kilometre.
# These are estimates, not live fares.
TRANSPORT_RATES = {
    "car": 12.0,
    "bus": 2.0,
    "train": 1.5,
    "flight": 6.0,
    "taxi": 18.0
}


def calculate_transport_cost(distance_km, transport_mode, passengers=1):
    """
    Calculate estimated transportation cost.

    Args:
        distance_km: Distance in kilometres.
        transport_mode: car, bus, train, flight, or taxi.
        passengers: Number of passengers.

    Returns:
        Estimated total cost.
    """

    if distance_km < 0:
        return {"error": "Distance cannot be negative."}

    if passengers <= 0:
        return {"error": "Passengers must be at least 1."}

    mode = transport_mode.lower().strip()

    if mode not in TRANSPORT_RATES:
        return {
            "error": "Unsupported transport mode.",
            "available_modes": list(TRANSPORT_RATES.keys())
        }

    rate = TRANSPORT_RATES[mode]

    # Car and taxi rates are treated as vehicle costs.
    # Other modes are calculated per passenger.
    if mode in ["car", "taxi"]:
        total_cost = distance_km * rate
    else:
        total_cost = distance_km * rate * passengers

    return {
        "transport_mode": mode,
        "distance_km": round(distance_km, 2),
        "passengers": passengers,
        "estimated_rate_per_km": rate,
        "estimated_total_cost": round(total_cost, 2)
    }


def compare_transport_modes(distance_km, passengers=1):
    """
    Compare estimated costs across all supported transport modes.
    """

    comparison = []

    for mode in TRANSPORT_RATES:
        result = calculate_transport_cost(
            distance_km,
            mode,
            passengers
        )

        if "error" not in result:
            comparison.append(result)

    return sorted(
        comparison,
        key=lambda item: item["estimated_total_cost"]
    )