"""
RoamAI - PDF Generator

Generates downloadable PDF travel itineraries using ReportLab.
"""

from xml.sax.saxutils import escape as xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)


def _safe_pdf_text(value):
    """Escape XML entities and replace unsupported Unicode currency glyphs for ReportLab."""
    text = str(value if value is not None else "")
    text = text.replace("₹", "INR ").replace("–", "-").replace("—", "-")
    return xml_escape(text)


def generate_travel_pdf(
    filename,
    trip_details,
    itinerary,
    budget_details=None
):
    """
    Generate a PDF travel itinerary.

    Args:
        filename: Output PDF file path.
        trip_details: Dictionary containing trip information.
        itinerary: Day-wise itinerary dictionary.
        budget_details: Optional dictionary containing expenses.

    Returns:
        True if PDF generation succeeds, otherwise False.
    """

    try:
        document = SimpleDocTemplate(
            filename,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "RoamAITitle",
            parent=styles["Title"],
            textColor=colors.HexColor("#174A6E"),
            fontSize=24,
            spaceAfter=15
        )

        heading_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#174A6E"),
            spaceBefore=12,
            spaceAfter=8
        )

        body_style = styles["BodyText"]

        story = []

        # Document title
        story.append(
            Paragraph("RoamAI Travel Planner", title_style)
        )

        story.append(
            Paragraph("Your Personalized Travel Itinerary", body_style)
        )

        story.append(Spacer(1, 20))

        # Trip information
        story.append(
            Paragraph("Trip Details", heading_style)
        )

        trip_data = [
            ["Information", "Details"],
            ["Starting Point", _safe_pdf_text(trip_details.get("origin") or "N/A")],
            ["Destination", _safe_pdf_text(trip_details.get("destination") or "N/A")],
            ["Start Date", _safe_pdf_text(trip_details.get("start_date") or "N/A")],
            ["End Date", _safe_pdf_text(trip_details.get("end_date") or "N/A")],
            ["Number of Days", _safe_pdf_text(trip_details.get("days") or "N/A")],
            ["Travelers", _safe_pdf_text(trip_details.get("travelers") or "N/A")],
            ["Travel Style", _safe_pdf_text(str(trip_details.get("travel_style") or "Standard").title())],
        ]
        if trip_details.get("hotel"):
            trip_data.append(["Recommended Stay", _safe_pdf_text(trip_details["hotel"])])

        trip_table = Table(
            trip_data,
            colWidths=[2 * inch, 4 * inch]
        )

        trip_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#174A6E")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("PADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP")
            ])
        )

        story.append(trip_table)
        story.append(Spacer(1, 20))

        # Daily itinerary
        story.append(
            Paragraph("Day-wise Travel Itinerary", heading_style)
        )

        if itinerary:
            for day, activities in itinerary.items():

                story.append(
                    Paragraph(_safe_pdf_text(day), styles["Heading3"])
                )

                for time_slot, activity in activities.items():

                    if activity:
                        if isinstance(activity, dict):
                            name = activity.get(
                                "name",
                                "Unnamed Activity"
                            )
                            location = (
                                activity.get("location")
                                or activity.get("address")
                                or ""
                            )
                            description = activity.get("description") or ""
                            extra_parts = [p for p in (description, location) if p]
                            extra = f" ({' - '.join(extra_parts)})" if extra_parts else ""
                        else:
                            name = str(activity)
                            extra = ""

                        text = (
                            f"<b>{_safe_pdf_text(time_slot)}:</b> "
                            f"{_safe_pdf_text(name)}{_safe_pdf_text(extra)}"
                        )
                    else:
                        text = f"<b>{_safe_pdf_text(time_slot)}:</b> Free time"

                    story.append(
                        Paragraph(text, body_style)
                    )
                    story.append(Spacer(1, 5))

                story.append(Spacer(1, 10))

        else:
            story.append(
                Paragraph("No itinerary available.", body_style)
            )

        # Budget information
        if budget_details:

            story.append(
                Paragraph("Estimated Travel Budget", heading_style)
            )

            budget_data = [["Category", "Amount"]]

            for category, amount in budget_details.items():
                if isinstance(amount, (int, float)):
                    formatted_amount = f"{amount:,.0f}"
                else:
                    formatted_amount = _safe_pdf_text(amount)

                budget_data.append([
                    _safe_pdf_text(str(category).replace("_", " ").title()),
                    formatted_amount
                ])

            budget_table = Table(
                budget_data,
                colWidths=[3 * inch, 3 * inch]
            )

            budget_table.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#174A6E")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("PADDING", (0, 0), (-1, -1), 8)
                ])
            )

            story.append(budget_table)

        story.append(Spacer(1, 25))

        story.append(
            Paragraph(
                "Generated by RoamAI - Your Worldwide Travel Planner",
                body_style
            )
        )

        document.build(story)

        return True

    except Exception as error:
        print(f"PDF generation error: {error}")
        return False