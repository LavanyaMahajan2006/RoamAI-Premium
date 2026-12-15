"""
RoamAI - Budget Optimizer

Divides the user's travel budget into different expense categories
and calculates estimated travel costs.
"""


def optimize_budget(total_budget, preferences=None):
    """
    Divide the total budget into travel expense categories.
    """

    if total_budget <= 0:
        return {"error": "Please enter a valid budget."}

    preferences = preferences or {}

    # Default budget distribution
    percentages = {
        "accommodation": 0.35,
        "food": 0.25,
        "transport": 0.20,
        "activities": 0.15,
        "miscellaneous": 0.05
    }

    # Allow users to customize their spending priorities
    if preferences.get("budget_style") == "budget":
        percentages = {
            "accommodation": 0.25,
            "food": 0.25,
            "transport": 0.25,
            "activities": 0.15,
            "miscellaneous": 0.10
        }

    elif preferences.get("budget_style") == "luxury":
        percentages = {
            "accommodation": 0.45,
            "food": 0.20,
            "transport": 0.15,
            "activities": 0.15,
            "miscellaneous": 0.05
        }

    budget = {}

    for category, percentage in percentages.items():
        budget[category] = round(total_budget * percentage, 2)

    budget["total_budget"] = round(total_budget, 2)

    return budget


def calculate_total_expenses(expenses):
    """
    Calculate the total of all estimated expenses.
    """

    return round(sum(float(amount or 0) for amount in expenses.values()), 2)


def check_budget(total_budget, expenses):
    """
    Check whether estimated expenses fit within the budget.
    """

    total_expenses = calculate_total_expenses(expenses)

    remaining = round(total_budget - total_expenses, 2)

    return {
        "total_budget": round(total_budget, 2),
        "total_expenses": total_expenses,
        "remaining_budget": remaining,
        "within_budget": remaining >= 0
    }


def get_budget_status(total_budget, expenses):
    """
    Return a readable budget status.
    """

    result = check_budget(total_budget, expenses)

    if result["within_budget"]:
        result["message"] = "Your estimated trip expenses are within budget."
    else:
        result["message"] = "Your estimated trip expenses exceed your budget."

    return result