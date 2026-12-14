from datetime import datetime

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("travel")

# Fake data: the same flights run every day
FLIGHTS = {
    "F1": {
        "from": "BLR",
        "to": "BOM",
        "departs": "06:00",
        "arrives": "07:45",
        "fare": 5200,
    },
    "F2": {
        "from": "BLR",
        "to": "BOM",
        "departs": "07:30",
        "arrives": "09:15",
        "fare": 7400,
    },
    "F3": {
        "from": "BLR",
        "to": "BOM",
        "departs": "09:30",
        "arrives": "11:15",
        "fare": 3900,
    },
    "R1": {
        "from": "BOM",
        "to": "BLR",
        "departs": "19:00",
        "arrives": "20:45",
        "fare": 4800,
    },
    "R2": {
        "from": "BOM",
        "to": "BLR",
        "departs": "21:30",
        "arrives": "23:15",
        "fare": 6500,
    },
}
MEETINGS = {
    "2026-12-15": {
        "title": "Client meeting",
        "city": "BOM",
        "start": "11:00",
        "end": "16:00",
    }
}
BOOKINGS = set()


def to_iso(day: str) -> str:
    """Accept 2026-12-15 or 15-12-2026 and return 2026-12-15."""
    for fmt in ("%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(day, fmt).date().isoformat()
        except ValueError:
            pass
    raise ToolError("Invalid date. Use YYYY-MM-DD, for example 2026-12-15.")


@mcp.tool()
def check_calendar(day: str) -> dict:
    """Get the meeting on a date (YYYY-MM-DD)."""
    return MEETINGS.get(to_iso(day), {"message": "No meeting on this date"})


@mcp.tool()
def search_flights(origin: str, destination: str, day: str) -> list[dict]:
    """Search flights. Use airport codes like BLR or BOM, and a YYYY-MM-DD date."""
    day = to_iso(day)
    return [
        {"id": fid, "day": day, **f}
        for fid, f in FLIGHTS.items()
        if f["from"] == origin and f["to"] == destination
    ]


@mcp.tool()
def book_flight(flight_id: str, day: str) -> str:
    """Book one flight on a date. This spends money."""
    if flight_id not in FLIGHTS:
        raise ToolError("Unknown flight")
    day = to_iso(day)
    if (flight_id, day) in BOOKINGS:
        raise ToolError("Already booked")
    origin = FLIGHTS[flight_id]["from"]
    if any(FLIGHTS[f]["from"] == origin and d == day for f, d in BOOKINGS):
        raise ToolError("This leg of the trip is already booked")
    BOOKINGS.add((flight_id, day))
    return f"Booked {flight_id} on {day}"


@mcp.resource("travel://profile")
def traveller_profile() -> dict:
    """The traveller's home airport and preferences."""
    return {"name": "Asha", "home_airport": "BLR", "seat": "aisle"}


@mcp.prompt()
def plan_trip(city: str, day: str) -> str:
    """Plan a same-day work trip."""
    return (
        f"I have a client meeting in {city} on {day}. "
        "Plan a same-day return trip. Check my calendar first."
    )


if __name__ == "__main__":
    mcp.run()
