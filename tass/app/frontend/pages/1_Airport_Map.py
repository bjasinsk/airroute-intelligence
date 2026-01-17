"""Interaktywna mapa lotnisk."""

from components.flight_table import render_flights_table
from components.map_renderer import render_airport_map
from components.styles import apply_styles
from services.api_client import APIError, FlightAPIClient
from services.map_service import MapService
import streamlit as st

st.set_page_config(
    page_title="Mapa Lotnisk | SkyFinder",
    page_icon="🗺️",
    layout="wide",
)

apply_styles()

st.title("🗺️ Interaktywna Mapa Lotnisk")
st.markdown(
    "Przeglądaj lotniska w Europie i odkryj najlepsze połączenia lotnicze. "
    "Kliknij na dowolny marker lotniska, aby zobaczyć top 5 polecanych lotów z tego miejsca."
)
st.divider()

api_client = FlightAPIClient()
map_service = MapService()

if "selected_airport" not in st.session_state:
    st.session_state["selected_airport"] = None
if "sort_by" not in st.session_state:
    st.session_state["sort_by"] = "price"


@st.cache_data(ttl=3600)
def load_airports():
    return api_client.get_all_airports()


try:
    with st.spinner("Ładowanie lotnisk..."):
        airports = load_airports()

    if not airports:
        st.error("Nie znaleziono lotnisk w bazie danych.")
        st.stop()

    prepared_airports = map_service.prepare_airport_markers(airports)

    # Determine map center and zoom based on selection
    selected_airport_code = st.session_state.get("selected_airport")
    map_center = map_service.calculate_map_center(prepared_airports)
    zoom_level = 4

    if selected_airport_code:
        found_airport = next((a for a in airports if a["iata"] == selected_airport_code), None)
        if found_airport and found_airport.get("latitude") and found_airport.get("longitude"):
            map_center = (found_airport["latitude"], found_airport["longitude"])
            zoom_level = 9

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Lotniska Ogółem", len(airports))
    with col2:
        total_flights = sum(a.get("outgoing_flights_count", 0) for a in airports)
        st.metric("Trasy Lotnicze Ogółem", total_flights)
    with col3:
        if st.session_state["selected_airport"]:
            st.metric("Wybrane Lotnisko", st.session_state["selected_airport"])
        else:
            st.metric("Wybrane Lotnisko", "Brak")

    st.markdown("---")

    col_sort1, col_sort2 = st.columns([2, 1])
    with col_sort1:
        st.subheader("Wybierz Lotnisko na Mapie")
        st.markdown(
            "**Legenda:** 🔵 Małe lotniska (0-50 lotów) | 🔵 Średnie huby (51-150 lotów) | 🟢 Główne huby (151+ lotów)"
        )
    with col_sort2:
        sort_options = {
            "💰 Najtańsze": "price",
            "⏱️ Najkrótsze": "duration",
            "⭐ Najlepszy WJP": "wjp",
            "📊 Najpopularniejsze": "reviews",
        }
        selected_sort = st.selectbox(
            "Sortuj loty według:",
            options=list(sort_options.keys()),
            index=0,
            key="sort_selector",
        )
        st.session_state["sort_by"] = sort_options[selected_sort]

    st.components.v1.html(
        """
        <script>
        window.addEventListener('message', function(event) {
            if (event.data && event.data.type === 'airport-click') {
                console.log('Received airport click:', event.data.iata);
                const url = new URL(window.location);
                url.searchParams.set('selected_airport', event.data.iata);
                window.history.pushState({}, '', url);
                window.parent.postMessage({type: 'streamlit:rerun'}, '*');
            }
        });
        </script>
        """,
        height=0,
    )

    query_params = st.query_params
    if "selected_airport" in query_params:
        selected_from_query = query_params["selected_airport"]
        if selected_from_query != st.session_state["selected_airport"]:
            st.session_state["selected_airport"] = selected_from_query
            st.query_params.clear()
            st.rerun()

    selected_iata = render_airport_map(
        prepared_airports,
        center=map_center,
        zoom=zoom_level,
        selected_iata=selected_airport_code,
    )

    with st.expander("🔧 Debug Info", expanded=False):
        st.write(f"**Wykryto kliknięcie:** {selected_iata}")
        st.write(f"**Aktualnie wybrane:** {st.session_state['selected_airport']}")
        st.write(f"**Czy różne?:** {selected_iata != st.session_state['selected_airport']}")
        st.write(f"**Query params:** {dict(query_params)}")

    if selected_iata and selected_iata != st.session_state["selected_airport"]:
        st.session_state["selected_airport"] = selected_iata
        st.rerun()

    if st.session_state["selected_airport"]:
        st.markdown("---")
        iata = st.session_state["selected_airport"]

        airport_info = next(
            (a for a in airports if a["iata"] == iata),
            None,
        )

        if airport_info:
            st.subheader(f"✈️ Loty z {airport_info['name']} ({iata})")
            st.markdown(
                f"**Lokalizacja:** {airport_info['city']}, {airport_info['country']} | "
                f"**Połączenia wylotowe:** {airport_info['outgoing_flights_count']}"
            )

        @st.cache_data(ttl=300)
        def get_flights_for_airport(airport_iata: str, sort_criterion: str):
            return api_client.get_top_flights(airport_iata, limit=5, weights={"sort_by": sort_criterion})

        sort_by = st.session_state.get("sort_by", "price")
        with st.spinner(f"Ładowanie najlepszych lotów z {iata}..."):
            try:
                flights_data = get_flights_for_airport(iata, sort_by)
                recommendations = flights_data.get("recommendations", [])

                if recommendations:
                    render_flights_table(iata, recommendations, sort_by)
                else:
                    st.warning(
                        f"Brak dostępnych rekomendacji lotów z {iata}. "
                        "To lotnisko może nie mieć żadnych połączeń wylotowych w bazie danych."
                    )

            except APIError as e:
                st.error(f"Błąd ładowania lotów: {e}")
                st.info(
                    "Upewnij się, że backend działa na http://localhost:8000 "
                    "i baza danych jest poprawnie skonfigurowana."
                )

        if st.button("🔄 Wyczyść Wybór"):
            st.session_state["selected_airport"] = None
            st.rerun()

    else:
        st.info(
            "👆 Kliknij na dowolny marker lotniska na mapie powyżej, aby zobaczyć "
            "top 5 polecanych lotów z tego miejsca, uszeregowanych według wyniku WJP "
            "(ważona kombinacja ceny, komfortu, WiFi i jakości obsługi)."
        )

except APIError as e:
    st.error(f"Nie udało się załadować danych lotnisk: {e}")
    st.info(
        "Upewnij się, że:\n"
        "- Backend działa: `uv run uvicorn tass.app.backend.main:app --reload`\n"
        "- Baza danych jest skonfigurowana z prawidłowymi poświadczeniami Neo4j w `.env`"
    )
except Exception as e:
    st.error(f"Wystąpił nieoczekiwany błąd: {e}")
    st.exception(e)
