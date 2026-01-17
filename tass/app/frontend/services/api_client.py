"""API client for backend communication."""

import os
from typing import Dict, List, Optional

import requests


class APIError(Exception):
    """Custom exception for API errors."""

    pass


class FlightAPIClient:
    """Wrapper for backend API calls."""

    def __init__(self, base_url: Optional[str] = None):
        """
        Initialize API client.

        Args:
            base_url: Backend API base URL (default: from env or localhost:8000)
        """
        if base_url is None:
            base_url = os.getenv("API_URL", "http://localhost:8000")
        self.base_url = base_url.rstrip("/")

    def get_all_airports(self) -> List[Dict]:
        """
        Fetch all airports with coordinates from backend.

        Returns:
            List of airport dictionaries with metadata

        Raises:
            APIError: If request fails
        """
        try:
            response = requests.get(f"{self.base_url}/airports/", timeout=10)
            response.raise_for_status()
            data = response.json()
            return data.get("airports", [])
        except requests.Timeout:
            raise APIError("Request timed out while fetching airports")
        except requests.RequestException as e:
            raise APIError(f"Failed to fetch airports: {e}")
        except (KeyError, ValueError) as e:
            raise APIError(f"Invalid response format: {e}")

    def get_top_flights(
        self,
        iata: str,
        limit: int = 5,
        weights: Optional[Dict[str, float]] = None,
    ) -> Dict:
        """
        Fetch top recommended flights from a specific airport.

        Args:
            iata: Airport IATA code
            limit: Number of recommendations to return (1-20)
            weights: Optional dict with parameters:
                - sort_by: Sort criterion ("price", "duration", "wjp", "reviews")
                - w_price: Price weight (for WJP calculation)
                - w_comfort: Comfort weight (for WJP calculation)
                - w_wifi: WiFi weight (for WJP calculation)
                - w_service: Service weight (for WJP calculation)

        Returns:
            Dictionary with origin_airport and recommendations list

        Raises:
            APIError: If request fails or airport not found
        """
        params = {"limit": limit}

        if weights:
            params.update(weights)

        try:
            response = requests.get(
                f"{self.base_url}/airports/{iata.upper()}/top-flights/",
                params=params,
                timeout=10,
            )

            if response.status_code == 404:
                raise APIError(f"Airport {iata.upper()} not found")

            response.raise_for_status()
            return response.json()

        except requests.Timeout:
            raise APIError("Request timed out while fetching flights")
        except requests.RequestException as e:
            if hasattr(e, "response") and e.response is not None:
                if e.response.status_code == 404:
                    raise APIError(f"Airport {iata.upper()} not found")
            raise APIError(f"Failed to fetch flights from {iata}: {e}")
        except (KeyError, ValueError) as e:
            raise APIError(f"Invalid response format: {e}")
