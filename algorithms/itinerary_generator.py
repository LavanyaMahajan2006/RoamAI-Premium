import random
import re
from collections import defaultdict

from algorithms.route_optimizer import optimize_route


# ---------------------------------------------------------
# DESTINATION KNOWLEDGE BASE
# Add more destinations here whenever needed.
# ---------------------------------------------------------

DESTINATIONS = {

    "manali": {
        "days": [
            {
                "title": "Arrival + Explore Manali",
                "activities": [
                    ("Check-in and relax", "Settle into your hotel after your journey."),
                    ("Hadimba Devi Temple", "Explore this beautiful wooden temple surrounded by cedar forest."),
                    ("Manali Nature Park", "Enjoy a peaceful walk among the trees."),
                    ("Mall Road", "Explore local shops, cafés and markets."),
                    ("Himachali dinner", "Try local Himachali dishes at a restaurant.")
                ]
            },
            {
                "title": "Old Manali Experience",
                "activities": [
                    ("Breakfast in Old Manali", "Enjoy breakfast at a mountain café."),
                    ("Manu Temple", "Visit this peaceful temple in Old Manali."),
                    ("Old Manali streets", "Explore cafés, local shops and traditional streets."),
                    ("Club House", "Enjoy indoor recreation and riverside surroundings."),
                    ("Manalsu River", "Spend a relaxing evening near the river.")
                ]
            },
            {
                "title": "Adventure Day",
                "activities": [
                    ("Breakfast", "Have an early breakfast before heading out."),
                    ("Solang Valley", "Enjoy spectacular mountain and valley views."),
                    ("Adventure activities", "Try available activities such as paragliding or ropeway rides."),
                    ("Mountain-view lunch", "Enjoy lunch with beautiful mountain scenery."),
                    ("Return to Manali", "Relax at your hotel after the adventure.")
                ]
            },
            {
                "title": "Mountain Excursion",
                "activities": [
                    ("Early breakfast", "Start your day early for the mountain excursion."),
                    ("Atal Tunnel", "Experience this remarkable mountain tunnel."),
                    ("Sissu", "Explore the beautiful mountain village and its scenery."),
                    ("Sissu Waterfall", "Visit the waterfall if accessible."),
                    ("Return to Manali", "Travel back and enjoy a relaxed evening.")
                ]
            },
            {
                "title": "Culture + Departure",
                "activities": [
                    ("Vashisht Temple", "Visit the temple and explore the surrounding area."),
                    ("Hot springs", "Experience the famous natural hot springs."),
                    ("Local shopping", "Buy souvenirs and explore Manali markets."),
                    ("Lunch", "Enjoy your final meal in Manali."),
                    ("Departure", "Check out and begin your return journey.")
                ]
            }
        ]
    },

    "jaipur": {
        "days": [
            {
                "title": "Arrival + Pink City",
                "activities": [
                    ("Hotel check-in", "Settle into your hotel and relax."),
                    ("Hawa Mahal", "See Jaipur's iconic Palace of Winds."),
                    ("City Palace", "Explore royal courtyards, museums and architecture."),
                    ("Jantar Mantar", "Discover the historic astronomical instruments."),
                    ("Rajasthani dinner", "Try dal baati churma and other local dishes.")
                ]
            },
            {
                "title": "Forts and Royal History",
                "activities": [
                    ("Breakfast", "Enjoy a traditional Rajasthani breakfast."),
                    ("Amber Fort", "Explore the magnificent hilltop fort."),
                    ("Panna Meena ka Kund", "See the historic stepwell."),
                    ("Jaigarh Fort", "Discover Jaipur's historic military architecture."),
                    ("Local dinner", "Enjoy traditional Rajasthani food.")
                ]
            },
            {
                "title": "Culture and Shopping",
                "activities": [
                    ("Albert Hall Museum", "Explore art, history and cultural collections."),
                    ("Birla Mandir", "Visit the beautiful white marble temple."),
                    ("Johari Bazaar", "Shop for jewellery and traditional items."),
                    ("Bapu Bazaar", "Explore textiles, footwear and handicrafts."),
                    ("Rajasthani street food", "Try local snacks and sweets.")
                ]
            },
            {
                "title": "Nature and Scenic Jaipur",
                "activities": [
                    ("Breakfast", "Start with a relaxed breakfast."),
                    ("Jal Mahal", "Enjoy views of the Water Palace."),
                    ("Gaitore Ki Chhatriyan", "Explore the beautiful royal cenotaphs."),
                    ("Nahargarh Fort", "Enjoy panoramic views of Jaipur."),
                    ("Sunset experience", "Watch the sunset over the Pink City.")
                ]
            },
            {
                "title": "Final Jaipur Experience + Departure",
                "activities": [
                    ("Patrika Gate", "Explore its colourful architectural details."),
                    ("Local shopping", "Pick up souvenirs and handicrafts."),
                    ("Traditional lunch", "Enjoy your final Rajasthani meal."),
                    ("Hotel checkout", "Collect your belongings."),
                    ("Departure", "Begin your return journey.")
                ]
            }
        ]
    },

    "goa": {
        "days": [
            {
                "title": "Arrival + North Goa",
                "activities": [
                    ("Hotel check-in", "Settle into your accommodation."),
                    ("Calangute Beach", "Enjoy Goa's lively beach atmosphere."),
                    ("Baga Beach", "Explore the beach and nearby cafés."),
                    ("Beachside sunset", "Relax and enjoy the coastal scenery."),
                    ("Goan dinner", "Try traditional Goan cuisine.")
                ]
            },
            {
                "title": "Historic Goa",
                "activities": [
                    ("Breakfast", "Enjoy breakfast at a local café."),
                    ("Basilica of Bom Jesus", "Explore this famous historic church."),
                    ("Se Cathedral", "Discover Old Goa's Portuguese heritage."),
                    ("Fontainhas", "Walk through the colourful Latin Quarter."),
                    ("Panaji", "Enjoy the restaurants and riverside atmosphere.")
                ]
            },
            {
                "title": "Adventure and Beaches",
                "activities": [
                    ("Breakfast", "Start your beach day."),
                    ("Anjuna Beach", "Explore the scenic coastline."),
                    ("Vagator Beach", "Enjoy dramatic coastal views."),
                    ("Water activities", "Try available water sports with licensed operators."),
                    ("Beachside dinner", "Enjoy a relaxed evening by the sea.")
                ]
            },
            {
                "title": "South Goa Escape",
                "activities": [
                    ("Early breakfast", "Prepare for a day trip."),
                    ("Colva Beach", "Enjoy the beautiful sandy coastline."),
                    ("Benaulim Beach", "Relax in a quieter beach setting."),
                    ("Local seafood lunch", "Try regional Goan specialities."),
                    ("Sunset by the beach", "Enjoy a peaceful coastal evening.")
                ]
            },
            {
                "title": "Shopping + Departure",
                "activities": [
                    ("Breakfast", "Enjoy your final Goan breakfast."),
                    ("Local market", "Shop for souvenirs and local products."),
                    ("Beach visit", "Spend some final time by the sea."),
                    ("Lunch", "Enjoy a final Goan meal."),
                    ("Departure", "Check out and travel onward.")
                ]
            }
        ]
    },

    "amritsar": {
        "days": [
            {
                "title": "Arrival + Golden Temple",
                "activities": [
                    ("Hotel check-in", "Settle in and relax."),
                    ("Golden Temple", "Visit the sacred Sikh shrine."),
                    ("Langar experience", "Experience the community kitchen."),
                    ("Heritage Street", "Explore the historic surroundings."),
                    ("Punjabi dinner", "Try traditional Punjabi food.")
                ]
            },
            {
                "title": "History and Heritage",
                "activities": [
                    ("Breakfast", "Enjoy a traditional Punjabi breakfast."),
                    ("Jallianwala Bagh", "Visit this important historical memorial."),
                    ("Partition Museum", "Learn about the history of Partition."),
                    ("Town Hall area", "Explore Amritsar's heritage district."),
                    ("Local food walk", "Try kulcha, chole and lassi.")
                ]
            },
            {
                "title": "Wagah Border Experience",
                "activities": [
                    ("Breakfast", "Start your day with a relaxed meal."),
                    ("Durgiana Temple", "Explore this beautiful temple."),
                    ("Local shopping", "Discover Punjabi textiles and souvenirs."),
                    ("Wagah-Attari Border", "Experience the famous flag-lowering ceremony, subject to schedule and access."),
                    ("Dinner", "Enjoy a Punjabi dinner back in the city.")
                ]
            },
            {
                "title": "Food and Local Culture",
                "activities": [
                    ("Breakfast", "Try Amritsari kulcha."),
                    ("Local markets", "Explore traditional shopping streets."),
                    ("Gobindgarh Fort", "Discover the city's historic fort."),
                    ("Punjabi lunch", "Enjoy local specialities."),
                    ("Evening at Golden Temple", "Experience the shrine in the evening.")
                ]
            },
            {
                "title": "Final Visit + Departure",
                "activities": [
                    ("Breakfast", "Enjoy your final breakfast in Amritsar."),
                    ("Local shopping", "Buy souvenirs and Punjabi products."),
                    ("Final food stop", "Try your favourite local dish again."),
                    ("Hotel checkout", "Collect your luggage."),
                    ("Departure", "Begin your return journey.")
                ]
            }
        ]
    },

    "jammu": {
        "days": [
            {
                "title": "Arrival + Jammu City",
                "activities": [
                    ("Hotel check-in", "Arrive, settle in and relax."),
                    ("Raghunath Temple", "Visit one of Jammu's most important temple complexes."),
                    ("Bahu Fort", "Explore the historic fort overlooking the Tawi River."),
                    ("Bagh-e-Bahu", "Enjoy the gardens and nearby river views."),
                    ("Dogra dinner", "Try local Dogra cuisine at a restaurant.")
                ]
            },
            {
                "title": "Culture and Heritage",
                "activities": [
                    ("Breakfast", "Enjoy a relaxed breakfast."),
                    ("Mubarak Mandi Palace", "Explore the historic royal palace complex."),
                    ("Amar Mahal Museum", "Discover art and Dogra royal history."),
                    ("Local markets", "Explore Raghunath Bazaar and nearby shops."),
                    ("Jammu food walk", "Try rajma-chawal, kaladi and local sweets.")
                ]
            },
            {
                "title": "Temples and Spiritual Sites",
                "activities": [
                    ("Early breakfast", "Start early for temple visits."),
                    ("Peer Kho Cave Temple", "Visit the historic cave shrine."),
                    ("Ranbireshwar Temple", "Explore this large Shiva temple."),
                    ("Ghaint Moti Bazaar", "Browse local shops and markets."),
                    ("Evening relaxation", "Return to the hotel or enjoy a local walk.")
                ]
            },
            {
                "title": "Excursion to Mansar or Patnitop",
                "activities": [
                    ("Early departure", "Leave early for a nearby mountain excursion."),
                    ("Mansar Lake", "Enjoy a peaceful lakeside walk, subject to road conditions."),
                    ("Local lunch", "Have lunch near Mansar or along the highway."),
                    ("Patnitop viewpoint", "Visit the hill station and scenic viewpoints if time permits."),
                    ("Return to Jammu", "Travel back and relax at the hotel.")
                ]
            },
            {
                "title": "Final Jammu Experience + Departure",
                "activities": [
                    ("Breakfast", "Enjoy your final breakfast in Jammu."),
                    ("Maharaja Hari Singh Park", "Take a relaxed morning walk."),
                    ("Souvenir shopping", "Buy local products and gifts."),
                    ("Lunch", "Enjoy a final Dogra meal."),
                    ("Departure", "Check out and begin your onward journey.")
                ]
            }
        ]
    },

    "paris": {
        "days": [
            {
                "title": "Arrival + Eiffel Tower",
                "activities": [
                    ("Hotel check-in", "Settle into your hotel."),
                    ("Eiffel Tower", "Visit Paris's iconic landmark."),
                    ("Champ de Mars", "Enjoy the gardens and tower views."),
                    ("Seine River", "Take a relaxing riverside walk."),
                    ("French dinner", "Enjoy a traditional Parisian meal.")
                ]
            },
            {
                "title": "Art and Royal History",
                "activities": [
                    ("Breakfast at a café", "Enjoy coffee and a French pastry."),
                    ("Louvre Museum", "Explore one of the world's most famous art museums."),
                    ("Tuileries Garden", "Relax in the historic gardens."),
                    ("Place de la Concorde", "Explore this famous Parisian square."),
                    ("Champs-Élysées", "Enjoy an evening walk and shopping.")
                ]
            },
            {
                "title": "Historic Paris",
                "activities": [
                    ("Breakfast", "Start your day at a local café."),
                    ("Notre-Dame area", "Explore the historic cathedral surroundings."),
                    ("Sainte-Chapelle", "Discover its famous stained-glass windows."),
                    ("Latin Quarter", "Explore historic streets and bookshops."),
                    ("Seine cruise", "Enjoy Paris from the river, subject to availability.")
                ]
            },
            {
                "title": "Artistic Montmartre",
                "activities": [
                    ("Breakfast", "Enjoy a relaxed Parisian breakfast."),
                    ("Montmartre", "Explore its artistic streets."),
                    ("Sacré-Cœur", "Visit the famous hilltop basilica."),
                    ("Place du Tertre", "Discover local artists and cafés."),
                    ("French dinner", "Enjoy dinner in Montmartre.")
                ]
            },
            {
                "title": "Shopping + Departure",
                "activities": [
                    ("Breakfast", "Enjoy your final Parisian breakfast."),
                    ("Local shopping", "Explore Parisian boutiques and stores."),
                    ("Souvenir shopping", "Pick up gifts and souvenirs."),
                    ("Lunch", "Enjoy a final French meal."),
                    ("Departure", "Check out and travel onward.")
                ]
            }
        ]
    }
}


# ---------------------------------------------------------
# DESTINATION MATCHING
# ---------------------------------------------------------

def normalize_destination(destination):
    return re.sub(r"[^a-z]", "", destination.lower().strip())


def find_destination(destination):

    destination = normalize_destination(destination)

    for name in DESTINATIONS:

        if name in destination or destination in name:
            return name

    return None


# ---------------------------------------------------------
# CLEAN SCRAPED ATTRACTIONS
# ---------------------------------------------------------

def clean_attractions(attractions):

    cleaned = []
    seen = set()

    if attractions is None:
        return cleaned

    for place in attractions:

        if isinstance(place, str):
            name = place
            details = {}
        else:
            details = place
            name = (
                details.get("name")
                or details.get("title")
                or details.get("display_name")
                or ""
            )

        name = str(name).strip()

        if not name:
            continue

        if name.lower() in {
            "unnamed attraction",
            "unknown",
            "none",
            "attraction"
        }:
            continue

        if len(name) < 3:
            continue

        key = name.lower()

        if key in seen:
            continue

        seen.add(key)

        cleaned.append({
            "name": name,
            "details": details
        })

    return cleaned


# ---------------------------------------------------------
# TRAVEL STYLE ADJUSTMENTS
# ---------------------------------------------------------

def style_note(style):

    style = (style or "balanced").lower()

    notes = {
        "adventure": "Prioritise outdoor activities and adventure experiences.",
        "family": "Keep the schedule comfortable and family-friendly.",
        "romantic": "Include scenic experiences, cafés and relaxed evenings.",
        "budget": "Prefer affordable activities, local markets and economical food.",
        "luxury": "Allow time for premium dining and comfortable experiences.",
        "solo": "Include flexible sightseeing, local culture and independent exploration."
    }

    for key, value in notes.items():

        if key in style:
            return value

    return "Maintain a balanced mix of sightseeing, food and relaxation."


def _match_scraped_details(activity_name, cleaned):
    """Find matching scraped attraction metadata (coordinates, address, hours) for an activity."""
    target = normalize_destination(activity_name)
    if not target:
        return {}
    for place in cleaned:
        candidate = normalize_destination(place["name"])
        if candidate and (target in candidate or candidate in target):
            return place.get("details") or {}
    return {}


def _build_activity_dict(name, description, slot=None, kind="sight", details=None):
    details = details or {}
    return {
        "name": name,
        "description": description,
        "slot": slot,
        "kind": kind,
        "latitude": details.get("latitude"),
        "longitude": details.get("longitude"),
        "address": details.get("address", ""),
        "opening_hours": details.get("opening_hours", ""),
        "category": details.get("category", ""),
        "website": details.get("website", ""),
        "distance_km": details.get("distance_km"),
    }


def _classify_curated_activity(name):
    lower = name.lower()
    if any(k in lower for k in ("check-in", "checkout", "departure", "early departure", "return to ")):
        return "logistics"
    if any(k in lower for k in ("breakfast", "lunch", "dinner", "food walk", "street food", "food stop", "langar")):
        return "meal"
    return "sight"


def _fallback_activity_for_slot(destination, day_index, slot_name):
    """Provide varied destination-aware activities when scraped attractions are exhausted."""
    city = destination.strip().title()
    catalog = {
        "Morning": [
            (f"Heritage & Architecture Walk in {city}", f"Explore historic neighbourhoods, landmarks and morning street life in {city}."),
            (f"Scenic Park & Nature Trail in {city}", f"Enjoy a refreshing morning walk in a local garden or nature spot in {city}."),
            (f"Cultural District Exploration in {city}", f"Visit local museums, galleries and cultural landmarks around {city}."),
            (f"Local Neighbourhood & Café Hopping in {city}", f"Discover iconic streets, local bakeries and heritage corners of {city}."),
        ],
        "Afternoon": [
            (f"Local Bazaar & Handicrafts in {city}", f"Browse regional markets, artisan shops and local specialities in {city}."),
            (f"City Centre & Landmark Tour in {city}", f"Explore notable civic squares, monuments and museums in {city}."),
            (f"Hidden Gems & Old Quarter of {city}", f"Stroll through traditional streets and discover lesser-known sights in {city}."),
            (f"Nearby Excursion around {city}", f"Take a short local trip to scenic spots just outside {city}."),
        ],
        "Evening": [
            (f"Sunset Viewpoint & Promenade in {city}", f"Catch golden hour views and enjoy the evening atmosphere in {city}."),
            (f"Evening Market & Street Walk in {city}", f"Experience vibrant evening markets, local music and cafés in {city}."),
            (f"Riverside / Waterfront Stroll in {city}", f"Unwind with an evening walk and scenic views in {city}."),
            (f"Cultural Evening Experience in {city}", f"Enjoy local performances, night bazaars or relaxed sightseeing in {city}."),
        ],
        "Additional": [
            (f"Souvenir & Artisan Stop in {city}", f"Pick up regional crafts, spices or keepsakes from {city}."),
            (f"Evening Photo Walk in {city}", f"Capture illuminated landmarks and evening street scenes in {city}."),
        ],
    }
    options = catalog.get(slot_name, catalog["Afternoon"])
    name, desc = options[day_index % len(options)]
    return _build_activity_dict(name, desc, slot=slot_name, kind="sight")


# ---------------------------------------------------------
# GENERATE A DESTINATION-SPECIFIC ITINERARY
# ---------------------------------------------------------

def generate_itinerary(
    destination,
    days,
    attractions=None,
    travel_style="Balanced",
    starting_point=None,
    pace="balanced"
):

    days = max(1, int(days))
    pace_key = (pace or "balanced").lower().strip()
    stops_per_day = {"relaxed": 2, "balanced": 3, "packed": 4}.get(pace_key, 3)

    destination_key = find_destination(destination)

    cleaned = clean_attractions(attractions)

    # Order scraped places geographically when coordinates are available
    located = [
        p for p in cleaned
        if p["details"].get("latitude") is not None
        and p["details"].get("longitude") is not None
    ]
    unlocated = [p for p in cleaned if p not in located]

    if len(located) > 1:
        try:
            opt_input = [
                {
                    **p["details"],
                    "name": p["name"],
                    "_cleaned": p
                }
                for p in located
            ]
            located = [item["_cleaned"] for item in optimize_route(opt_input).get("route", opt_input)]
        except Exception:
            pass

    ordered_places = located + unlocated

    itinerary = []
    sight_slots = ["Morning", "Afternoon", "Evening", "Additional"]

    # Use destination-specific travel knowledge when available.
    if destination_key:

        destination_days = DESTINATIONS[destination_key]["days"]
        used_curated = set()
        extra_place_idx = 0

        for index in range(days):

            if index < len(destination_days):
                day_data = destination_days[index]
                title = day_data["title"]
                raw_activities = day_data["activities"].copy()
            else:
                title = f"Explore more of {destination.title()}"
                raw_activities = []

            sights_for_day = []
            meals_for_day = []

            for act_name, act_desc in raw_activities:
                kind = _classify_curated_activity(act_name)
                if kind == "logistics":
                    continue
                if kind == "meal":
                    if "breakfast" not in act_name.lower():
                        meals_for_day.append((act_name, act_desc))
                    continue
                used_curated.add(normalize_destination(act_name))
                sights_for_day.append((act_name, act_desc, _match_scraped_details(act_name, cleaned)))

            # Top up with real scraped attractions if needed for extra days or packed pace
            while len(sights_for_day) < stops_per_day and extra_place_idx < len(ordered_places):
                candidate = ordered_places[extra_place_idx]
                extra_place_idx += 1
                if normalize_destination(candidate["name"]) in used_curated:
                    continue
                used_curated.add(normalize_destination(candidate["name"]))
                sights_for_day.append((
                    candidate["name"],
                    candidate["details"].get("description") or f"Explore {candidate['name']}.",
                    candidate["details"]
                ))

            sights_for_day = sights_for_day[:stops_per_day]

            activities = [
                _build_activity_dict(
                    name,
                    desc,
                    slot=sight_slots[i],
                    kind="sight",
                    details=details
                )
                for i, (name, desc, details) in enumerate(sights_for_day)
            ]

            for slot_name in sight_slots[len(activities):stops_per_day]:
                activities.append(_fallback_activity_for_slot(destination, index, slot_name))

            for m_idx, (m_name, m_desc) in enumerate(meals_for_day[:2]):
                m_slot = "Lunch" if ("lunch" in m_name.lower() or (m_idx == 0 and "dinner" not in m_name.lower())) else "Dinner"
                activities.append(_build_activity_dict(m_name, m_desc, slot=m_slot, kind="meal"))

            itinerary.append({
                "day": index + 1,
                "title": title,
                "activities": activities
            })

    # For destinations not in the knowledge base,
    # use real scraped places ordered efficiently without overwriting meal slots.
    else:

        places = ordered_places[:]
        place_index = 0

        for index in range(days):

            activities = []

            for slot_name in sight_slots[:stops_per_day]:

                if place_index < len(places):

                    place = places[place_index]
                    details = place["details"]
                    desc = details.get("description") or (
                        f"Explore {place['name']} and enjoy the local experience."
                    )

                    activities.append(_build_activity_dict(
                        place["name"],
                        desc,
                        slot=slot_name,
                        kind="sight",
                        details=details
                    ))

                    place_index += 1
                else:
                    activities.append(_fallback_activity_for_slot(destination, index, slot_name))

            itinerary.append({
                "day": index + 1,
                "title": f"Explore {destination.title()}",
                "activities": activities
            })

    return {
        "destination": destination,
        "starting_point": starting_point,
        "days": days,
        "pace": pace_key,
        "travel_style": travel_style,
        "style_note": style_note(travel_style),
        "itinerary": itinerary
    }