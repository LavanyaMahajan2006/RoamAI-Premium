"""
RoamAI - Recommendation Engine

Recommends destinations, hotels, restaurants, and attractions
using user preferences and weighted scoring.
"""


def calculate_score(item, preferences):
    """
    Calculate a recommendation score from 0 to 100.
    """

    preferences = preferences or {}
    score = 0.0

    # Rating preference (maximum 30 points; supports 5-point and 10-point scales)
    raw_rating = item.get("rating")
    if raw_rating is not None:
        try:
            rating = float(raw_rating)
            scale = 10.0 if rating > 5.0 else 5.0
            score += (max(0.0, min(rating, scale)) / scale) * 30.0
        except (TypeError, ValueError):
            pass

    # Budget preference (maximum 25 points when price is known)
    raw_price = item.get("price")
    budget = float(preferences.get("budget", 0) or 0)

    if budget > 0 and raw_price is not None:
        try:
            item_price = float(raw_price)
            if item_price > 0:
                if item_price <= budget:
                    score += 25.0
                elif item_price <= budget * 1.2:
                    score += 18.0
                elif item_price <= budget * 1.5:
                    score += 10.0
        except (TypeError, ValueError):
            pass

    # Category / type / cuisine preference (maximum 20 points)
    preferred_cat = preferences.get("category", "")
    preferred_cats = (
        [str(c).lower() for c in preferred_cat if c]
        if isinstance(preferred_cat, (list, tuple, set))
        else ([str(preferred_cat).lower()] if preferred_cat else [])
    )
    item_categories = " ".join(
        str(item.get(k, "") or "")
        for k in ("category", "type", "cuisine")
    ).lower()

    if preferred_cats and any(cat in item_categories for cat in preferred_cats):
        score += 20.0

    # Location preference across location / city / address (maximum 15 points)
    preferred_location = str(preferences.get("location", "") or "").strip().lower()
    item_location = " ".join(
        str(item.get(k, "") or "")
        for k in ("location", "city", "address")
    ).lower()

    if preferred_location and preferred_location in item_location:
        score += 15.0

    # Proximity & scraper data-quality tie-breaker (up to 10 points)
    distance = item.get("distance_km")
    if distance is not None:
        try:
            dist_val = float(distance)
            if dist_val <= 3:
                score += 6.0
            elif dist_val <= 8:
                score += 4.0
            elif dist_val <= 15:
                score += 2.0
        except (TypeError, ValueError):
            pass

    existing = item.get("recommendation_score")
    if existing is not None:
        try:
            score += min(max(float(existing), 0.0), 100.0) * 0.04
        except (TypeError, ValueError):
            pass

    return round(min(score, 100.0), 2)


def recommend_items(items, preferences, limit=10):
    """
    Rank items according to user preferences.

    Args:
        items: List of dictionaries containing item details.
        preferences: Dictionary containing user preferences.
        limit: Maximum number of recommendations.

    Returns:
        List of recommended items with recommendation scores.
    """

    recommendations = []

    for item in items:
        recommended_item = item.copy()

        recommended_item["recommendation_score"] = calculate_score(
            item, preferences
        )

        recommendations.append(recommended_item)

    recommendations.sort(
        key=lambda item: item["recommendation_score"],
        reverse=True
    )

    return recommendations[:limit]


def recommend_destinations(destinations, preferences, limit=10):
    return recommend_items(destinations, preferences, limit)


def recommend_hotels(hotels, preferences, limit=10):
    return recommend_items(hotels, preferences, limit)


def recommend_restaurants(restaurants, preferences, limit=10):
    return recommend_items(restaurants, preferences, limit)


def recommend_attractions(attractions, preferences, limit=10):
    return recommend_items(attractions, preferences, limit)