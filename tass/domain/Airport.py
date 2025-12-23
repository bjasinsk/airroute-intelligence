from dataclasses import dataclass
from typing import Optional


@dataclass
class Airport:
    name: str
    city: str
    country: str
    iata: str
    latitude: Optional[float]
    longitude: Optional[float]
