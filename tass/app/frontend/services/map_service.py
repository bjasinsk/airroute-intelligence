"""Business logic for map operations."""

from typing import Dict, List


class MapService:
    """Service for map-related business logic."""

    @staticmethod
    def prepare_airport_markers(airports: List[Dict]) -> List[Dict]:
        """
        Add marker styling metadata to airports.

        Args:
            airports: List of airport dictionaries

        Returns:
            List of airports with added marker_color and marker_radius fields
        """
        for airport in airports:
            flights_count = airport.get("outgoing_flights_count", 0)
            airport["marker_color"] = MapService._get_marker_color(flights_count)
            airport["marker_radius"] = MapService._get_marker_radius(flights_count)
        return airports

    @staticmethod
    def _get_marker_color(flights_count: int) -> str:
        """
        Get marker color based on flight count.

        Args:
            flights_count: Number of outgoing flights

        Returns:
            Hex color code
        """
        if flights_count > 150:
            return "#2ECC71"  # Green - major hub
        elif flights_count > 50:
            return "#00D1FF"  # Cyan - medium hub
        else:
            return "#007BFF"  # Blue - small airport

    @staticmethod
    def _get_marker_radius(flights_count: int) -> int:
        """
        Get marker radius based on flight count.

        Args:
            flights_count: Number of outgoing flights

        Returns:
            Radius in pixels (4-8)
        """
        if flights_count > 150:
            return 8
        elif flights_count > 50:
            return 6
        else:
            return 4

    @staticmethod
    def calculate_map_center(airports: List[Dict]) -> tuple[float, float]:
        """
        Calculate optimal map center point.

        Args:
            airports: List of airport dictionaries with latitude/longitude

        Returns:
            Tuple of (latitude, longitude) for map center
        """
        if not airports:
            # Default to Europe center
            return (50.0, 10.0)

        # Calculate median latitude and longitude
        lats = [a["latitude"] for a in airports if a.get("latitude")]
        lons = [a["longitude"] for a in airports if a.get("longitude")]

        if not lats or not lons:
            return (50.0, 10.0)

        # Use median instead of mean to be more robust to outliers
        lats.sort()
        lons.sort()
        med_lat = lats[len(lats) // 2]
        med_lon = lons[len(lons) // 2]

        return (med_lat, med_lon)

    @staticmethod
    def format_duration(minutes: float) -> str:
        """
        Format duration in minutes to "Xh Ym" format.

        Args:
            minutes: Duration in minutes

        Returns:
            Formatted string like "5h 30m"
        """
        hours = int(minutes // 60)
        mins = int(minutes % 60)

        if hours > 0 and mins > 0:
            return f"{hours}h {mins}m"
        elif hours > 0:
            return f"{hours}h"
        else:
            return f"{mins}m"
