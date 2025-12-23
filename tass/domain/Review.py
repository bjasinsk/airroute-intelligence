from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Union

from tass.domain.Airport import Airport


@dataclass
class Review:
    text: str
    airline: str
    origin: Union[Airport, str]
    destination: Union[Airport, str]
    via: Optional[Union[Airport, str, list[Union[Airport, str]]]]
    rating: Optional[float]
    date: Optional[datetime]
    seat_comfort: Optional[float] = None
    staff_service: Optional[float] = None
    food_beverages: Optional[float] = None
    inflight_entertainment: Optional[float] = None
    ground_service: Optional[float] = None
    wifi_connectivity: Optional[float] = None
    value_money: Optional[float] = None
    recommended: Optional[bool] = None
