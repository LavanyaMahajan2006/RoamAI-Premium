"""
RoamAI - Data Cleaner

Cleans and validates travel information collected by scrapers.
"""


def clean_text(value):
    """Remove unnecessary spaces from text."""

    if value is None:
        return ""

    return str(value).strip()


def clean_record(record):
    """Clean the values inside one dictionary."""

    cleaned = {}

    for key, value in record.items():

        if isinstance(value, str):
            cleaned[key] = clean_text(value)

        elif value is not None:
            cleaned[key] = value

        else:
            cleaned[key] = ""

    return cleaned


def remove_duplicates(records, unique_fields=None):
    """
    Remove duplicate records.

    unique_fields determines which fields identify a duplicate.
    """

    if unique_fields is None:
        unique_fields = ["name", "latitude", "longitude"]

    unique_records = []
    seen = set()

    for record in records:

        key = tuple(
            str(record.get(field, "")).strip().lower()
            for field in unique_fields
        )

        if key not in seen:
            seen.add(key)
            unique_records.append(record)

    return unique_records


def validate_coordinates(record):
    """Check whether latitude and longitude are valid."""

    try:
        latitude = float(record.get("latitude"))
        longitude = float(record.get("longitude"))

        return (
            -90 <= latitude <= 90
            and -180 <= longitude <= 180
        )

    except (ValueError, TypeError):
        return False


def clean_travel_data(records):
    """
    Complete cleaning process for scraped travel records.
    """

    cleaned_records = []

    for record in records:

        cleaned = clean_record(record)

        if not cleaned.get("name"):
            continue

        # Validate coordinates when they are provided.
        has_coordinates = (
            cleaned.get("latitude") not in ("", None)
            and cleaned.get("longitude") not in ("", None)
        )

        if has_coordinates and not validate_coordinates(cleaned):
            continue

        cleaned_records.append(cleaned)

    cleaned_records = remove_duplicates(cleaned_records)

    return cleaned_records


def clean_price(value):
    """Convert a price into a valid numerical value."""

    try:
        price = float(value)

        if price < 0:
            return None

        return round(price, 2)

    except (ValueError, TypeError):
        return None


def clean_rating(value):
    """Validate a rating between 0 and 5."""

    try:
        rating = float(value)

        if 0 <= rating <= 5:
            return round(rating, 1)

        return None

    except (ValueError, TypeError):
        return None