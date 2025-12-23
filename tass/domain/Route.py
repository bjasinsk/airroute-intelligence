from dataclasses import dataclass
from typing import Optional

from tass.domain.Airline import Airline
from tass.domain.Airport import Airport
from tass.domain.Review import Review


@dataclass
class Route:
    origin: Airport
    destination: Airport
    via: Optional[Airport | list[Airport]]
    airline: Airline
    days: list[int]  # 1-7
    reviews: list[Review]
    price: Optional[float] = None
    duration: Optional[float] = None  # in minutes
    distance: Optional[float] = None
    flights_per_week: Optional[float] = None
    score: Optional[float] = None
