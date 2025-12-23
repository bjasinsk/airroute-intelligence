from dataclasses import dataclass
from typing import Optional


@dataclass
class Airline:
    name: str
    icao: str
    seat_comfort: Optional[float] = None
    staff_service: Optional[float] = None
    food_beverages: Optional[float] = None
    inflight_entertainment: Optional[float] = None
    ground_service: Optional[float] = None
    wifi_connectivity: Optional[float] = None
    value_money: Optional[float] = None
    recommended: Optional[float] = None  # Percentage
    overall_score: Optional[float] = None
