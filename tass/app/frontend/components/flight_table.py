"""Flight recommendations table component."""

from typing import Dict, List

import pandas as pd
from services.map_service import MapService
import streamlit as st


def render_flights_table(origin_iata: str, flights: List[Dict], sort_by: str = "price") -> None:
    """
    Render table of top recommended flights.

    Args:
        origin_iata: Origin airport IATA code
        flights: List of flight recommendation dictionaries
        sort_by: Sort criterion used (for display)
    """
    if not flights:
        st.warning(f"Nie znaleziono lotów z {origin_iata}")
        return

    # Map sort_by to display text
    sort_labels = {
        "price": "według ceny (najtańsze)",
        "duration": "według czasu (najkrótsze)",
        "wjp": "według oceny WJP (najlepsze)",
        "reviews": "według popularności (najpopularniejsze)",
    }
    sort_label = sort_labels.get(sort_by, "")

    st.subheader(f"Top {len(flights)} Lotów z {origin_iata}")
    if sort_label:
        st.caption(f"Sortowanie: {sort_label}")

    # Create formatted data for display
    display_data = []
    for i, flight in enumerate(flights, 1):
        # Format duration
        duration_str = MapService.format_duration(flight["duration"])

        # Format route with arrows
        route = flight.get("route", [])
        if len(route) == 2:
            route_str = f"{route[0]} → {route[1]}"
        elif len(route) > 2:
            route_str = f"{route[0]} → {route[1]} → {route[2]}"
        else:
            route_str = " → ".join(route)

        # Create stopover indicator
        stopovers = flight.get("stopovers", 0)
        if stopovers == 0:
            stopover_str = "Bezpośredni"
        elif stopovers == 1:
            stopover_str = "1 przesiadka"
        else:
            stopover_str = f"{stopovers} przesiadki"

        display_data.append(
            {
                "Pozycja": f"#{i}",
                "Cel Podróży": f"{flight['destination_city']}, {flight['destination_country']}",
                "Trasa": route_str,
                "Typ": stopover_str,
                "Linia": flight["airline"],
                "Cena": f"€{flight['price']:.2f}",
                "Czas": duration_str,
                "Ocena WJP": f"{flight['wjp_score']:.2f}",
            }
        )

    # Display as dataframe
    df = pd.DataFrame(display_data)
    st.dataframe(df, use_container_width=True, hide_index=True)

    # Expandable details for each flight
    st.markdown("---")
    st.markdown("### Szczegóły Lotów")

    for i, flight in enumerate(flights, 1):
        with st.expander(f"#{i} - {flight['destination_city']} ({flight['destination_iata']})"):
            # Create columns for metrics
            col1, col2, col3, col4 = st.columns(4)

            # Helper function to format ratings
            def format_rating(value):
                if value is None or value == 0:
                    return "Brak danych"
                return f"{value}/5"

            with col1:
                comfort = flight.get("comfort", 0)
                st.metric(
                    label="Ocena Komfortu",
                    value=format_rating(comfort),
                    help="Ocena komfortu siedzeń z recenzji linii lotniczej",
                )

            with col2:
                wifi = flight.get("wifi", 0)
                st.metric(
                    label="Ocena WiFi",
                    value=format_rating(wifi),
                    help="Ocena łączności WiFi",
                )

            with col3:
                service = flight.get("service", 0)
                st.metric(
                    label="Ocena Obsługi",
                    value=format_rating(service),
                    help="Ocena obsługi personelu",
                )

            with col4:
                reviews = flight.get("reviews_count", 0)
                st.metric(
                    label="Recenzje",
                    value=reviews if reviews > 0 else "Brak",
                    help="Liczba recenzji klientów",
                )

            # Route visualization
            st.markdown("**Trasa:**")
            route = flight.get("route", [])
            if route:
                st.info(" → ".join(route))

            # Additional info
            st.markdown("**Informacje o Locie:**")
            info_col1, info_col2 = st.columns(2)

            with info_col1:
                st.markdown(f"- **Linia Lotnicza:** {flight['airline']}")
                st.markdown(f"- **Cena:** €{flight['price']:.2f}")

            with info_col2:
                st.markdown(f"- **Czas Trwania:** {MapService.format_duration(flight['duration'])}")
                st.markdown(f"- **Przesiadki:** {flight.get('stopovers', 0)}")
