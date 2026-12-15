"""
RoamAI - Currency Converter

Converts currencies using the free Frankfurter API.
No API key required.
"""

import requests

EXCHANGE_API = "https://api.frankfurter.dev/v1"


def get_exchange_rate(from_currency, to_currency):
    """
    Get the exchange rate between two currencies.
    """

    from_currency = from_currency.upper().strip()
    to_currency = to_currency.upper().strip()

    if from_currency == to_currency:
        return 1.0

    params = {
        "base": from_currency,
        "symbols": to_currency
    }

    try:
        response = requests.get(
            f"{EXCHANGE_API}/latest",
            params=params,
            timeout=15
        )

        response.raise_for_status()
        data = response.json()

        return data["rates"][to_currency]

    except (requests.RequestException, KeyError, ValueError) as error:
        print(f"Currency conversion error: {error}")
        return None


def convert_currency(amount, from_currency, to_currency):
    """
    Convert an amount from one currency to another.
    """

    try:
        amount = float(amount)

        if amount < 0:
            return None

        rate = get_exchange_rate(from_currency, to_currency)

        if rate is None:
            return None

        return round(amount * rate, 2)

    except (TypeError, ValueError):
        return None


def get_supported_currencies():
    """
    Retrieve currencies supported by the API.
    """

    try:
        response = requests.get(
            f"{EXCHANGE_API}/currencies",
            timeout=15
        )

        response.raise_for_status()

        return response.json()

    except (requests.RequestException, ValueError) as error:
        print(f"Currency list error: {error}")
        return {}


def get_travel_budget_in_currency(
    budget,
    original_currency,
    destination_currency
):
    """
    Convert a travel budget into the destination currency.
    """

    converted_amount = convert_currency(
        budget,
        original_currency,
        destination_currency
    )

    if converted_amount is None:
        return {
            "success": False,
            "message": "Currency conversion failed."
        }

    return {
        "success": True,
        "original_budget": budget,
        "original_currency": original_currency.upper(),
        "converted_budget": converted_amount,
        "destination_currency": destination_currency.upper()
    }