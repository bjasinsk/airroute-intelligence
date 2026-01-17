"""Folium map rendering component."""

from typing import Dict, List, Optional, Tuple

import folium
from streamlit_folium import st_folium


def render_airport_map(
    airports: List[Dict],
    center: Tuple[float, float] = (50.0, 10.0),
    zoom: int = 4,
    selected_iata: Optional[str] = None,
) -> Optional[str]:
    """
    Render interactive Folium map with airport markers.

    Args:
        airports: List of airport dictionaries with coordinates and metadata
        center: Map center coordinates (latitude, longitude)
        zoom: Initial zoom level
        selected_iata: IATA code of the selected airport (to open popup)

    Returns:
        Selected airport IATA code if clicked, None otherwise
    """
    # Create Folium map with lighter theme
    m = folium.Map(
        location=center,
        zoom_start=zoom,
        tiles="OpenStreetMap",
        attr="Map data © OpenStreetMap | SkyFinder",
    )

    # Create a mapping of coordinates to IATA codes for click detection
    # Use multiple precision levels to catch clicks reliably
    coord_to_iata = {}

    # Add markers for each airport
    for airport in airports:
        if not airport.get("latitude") or not airport.get("longitude"):
            continue

        # Get marker styling from prepared data
        color = airport.get("marker_color", "#007BFF")
        radius = airport.get("marker_radius", 5)
        flights_count = airport.get("outgoing_flights_count", 0)
        iata = airport["iata"]
        lat = airport["latitude"]
        lng = airport["longitude"]

        # Store coordinate mapping with multiple precision levels
        for precision in [2, 3, 4, 5]:
            coord_key = (round(lat, precision), round(lng, precision))
            coord_to_iata[coord_key] = iata

        # Create popup with button that triggers selection
        popup_html = f"""
        <div style='font-family: Arial; width: 220px;'>
            <h4 style='margin: 0 0 10px 0; color: #007BFF;'>{iata}</h4>
            <p style='margin: 5px 0;'><b>{airport["name"]}</b></p>
            <p style='margin: 5px 0;'>{airport["city"]}, {airport["country"]}</p>
            <p style='margin: 5px 0;'>Połączenia wylotowe: <b>{flights_count}</b></p>
            <button
                onclick="selectAirport('{iata}')"
                style='
                    margin-top: 10px;
                    width: 100%;
                    padding: 8px;
                    background-color: #007BFF;
                    color: white;
                    border: none;
                    border-radius: 5px;
                    cursor: pointer;
                    font-weight: bold;
                    font-size: 14px;
                '
                onmouseover="this.style.backgroundColor='#00D1FF'"
                onmouseout="this.style.backgroundColor='#007BFF'"
            >
                ✈️ Pokaż loty
            </button>
        </div>
        <script>
        function selectAirport(iata) {{
            // Change the marker's tooltip to trigger selection
            // This is a workaround to communicate the click to Streamlit
            var event = new CustomEvent('airport-selected', {{
                detail: {{ iata: iata }},
                bubbles: true
            }});
            document.dispatchEvent(event);

            // Also try to trigger a marker click programmatically
            console.log('Airport selected:', iata);

            // Store in session/local storage so Streamlit can read it
            if (window.parent && window.parent.postMessage) {{
                window.parent.postMessage({{ type: 'airport-click', iata: iata }}, '*');
            }}
        }}
        </script>
        """

        should_show_popup = selected_iata and iata == selected_iata

        # Add circle marker with simple IATA tooltip for direct extraction
        marker = folium.CircleMarker(
            location=[lat, lng],
            radius=radius,
            color=color,
            fill=True,
            fillColor=color,
            fillOpacity=0.7,
            weight=2,
            popup=folium.Popup(popup_html, max_width=270, show=should_show_popup),
            tooltip=f"{iata}",  # Simple IATA code for easy extraction
        )
        marker.add_to(m)

    # Render map with key to prevent unnecessary reloads
    map_data = st_folium(
        m,
        width=1400,
        height=600,
        key="airport_map",
        returned_objects=["last_object_clicked", "last_object_clicked_tooltip"],
    )

    # Method 1: Extract IATA directly from tooltip (most reliable)
    if map_data and map_data.get("last_object_clicked_tooltip"):
        tooltip = map_data["last_object_clicked_tooltip"]
        # Tooltip is now just the IATA code
        if tooltip and isinstance(tooltip, str):
            # Extract 3-letter IATA code
            tooltip_clean = tooltip.strip()
            if len(tooltip_clean) == 3 and tooltip_clean.isupper():
                # Verify it's a valid airport
                if any(a["iata"] == tooltip_clean for a in airports):
                    return tooltip_clean

    # Method 2: Check last_object_clicked for coordinates
    if map_data and map_data.get("last_object_clicked"):
        clicked = map_data["last_object_clicked"]
        if clicked and "lat" in clicked and "lng" in clicked:
            clicked_lat = clicked["lat"]
            clicked_lng = clicked["lng"]

            # Try different precision levels
            for precision in [2, 3, 4, 5]:
                coord_key = (round(clicked_lat, precision), round(clicked_lng, precision))
                if coord_key in coord_to_iata:
                    return coord_to_iata[coord_key]

            # If no match, find closest airport (within 0.01 degrees ~ 1km)
            min_dist = float("inf")
            closest_iata = None
            for airport in airports:
                if airport.get("latitude") and airport.get("longitude"):
                    dist = (airport["latitude"] - clicked_lat) ** 2 + (airport["longitude"] - clicked_lng) ** 2
                    if dist < min_dist and dist < 0.0001:  # ~10km threshold
                        min_dist = dist
                        closest_iata = airport["iata"]

            if closest_iata:
                return closest_iata

    return None
