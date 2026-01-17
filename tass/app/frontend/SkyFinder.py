from datetime import date, timedelta
import os

from components.styles import apply_styles
import requests
from services.api_client import FlightAPIClient
import streamlit as st

st.set_page_config(page_title="SkyFinder | Wyszukiwarka Lotów", layout="wide", page_icon="✈️")

# --- APPLY SHARED STYLES ---
apply_styles()

API_BASE_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
API_URL = f"{API_BASE_URL}/search-flights/"
PAGE_SIZE = 25


def init_session_state():
    if "current_page" not in st.session_state:
        st.session_state.current_page = 1
    if "last_search_params" not in st.session_state:
        st.session_state.last_search_params = {}


@st.cache_data(ttl=3600)
def get_airport_mapping():
    """Fetch all airports to provide name mapping."""
    try:
        client = FlightAPIClient(base_url=API_BASE_URL)
        airports = client.get_all_airports()
        return {a["iata"]: a for a in airports}
    except Exception:
        return {}


airport_map = get_airport_mapping()


def get_days_between(d_start, d_end):
    selected_days = set()
    delta = d_end - d_start
    for i in range(delta.days + 1):
        current_date = d_start + timedelta(days=i)
        selected_days.add(current_date.isoweekday())
    return list(selected_days)


sort_map = {"WJP (Ranking)": "wjp", "Najniższa Cena": "price", "Najkrótszy Czas": "duration"}

init_session_state()

st.title("✈️ SkyFinder")
st.markdown("### Znajdź idealne połączenie lotnicze oparte na grafie Neo4j")
st.divider()

c_s1, c_s2, c_s3 = st.columns([2, 1, 2])
with c_s1:
    sort_by_label = st.selectbox("🎯 Priorytet sortowania", options=list(sort_map.keys()))
with c_s2:
    st.write("")
    st.write("")
    is_reverse = st.checkbox("Sortuj malejąco", value=(sort_by_label == "WJP (Ranking)"))

with st.container(border=True):
    with st.form("search_form", border=False):
        col_a, col_b, col_c, col_d = st.columns(4)
        with col_a:
            start_airport = st.text_input("🛫 Wylot (IATA)", placeholder="np. WAW").upper()
        with col_b:
            end_airport = st.text_input("🛬 Przylot (IATA)", placeholder="np. POP").upper()
        with col_c:
            date_from = st.date_input("📅 Od", date.today())
        with col_d:
            date_to = st.date_input("📅 Do", date.today() + timedelta(days=7))

        st.write("**⚙️ Filtry połączenia**")
        f1, f2, f3, f4 = st.columns(4)
        with f1:
            max_stops = st.select_slider("Maks. przesiadek", options=[0, 1, 2, 3], value=2)
        with f2:
            min_score = st.slider("Min. ocena linii", 0.0, 5.0, 0.0)
        with f3:
            max_price = st.number_input("Budżet (€)", value=2000)
        with f4:
            max_dur = st.number_input("Maks. czas (min)", value=1440)

        with st.expander("⚖️ Zaawansowane wagi rankingu (WJP)"):
            use_custom_weights = st.checkbox("Aktywuj personalizację wag", value=False)
            w1, w2, w3, w4 = st.columns(4)
            with w1:
                w_p = st.slider("Cena", 0.0, 1.0, 0.5)
            with w2:
                w_c = st.slider("Komfort", 0.0, 1.0, 0.5)
            with w3:
                w_w = st.slider("Wi-Fi", 0.0, 1.0, 0.2)
            with w4:
                w_s = st.slider("Obsługa", 0.0, 1.0, 0.2)

        _, btn_col, _ = st.columns([2, 1, 2])
        with btn_col:
            submitted = st.form_submit_button("🔍 SZUKAJ POŁĄCZEŃ", use_container_width=True)


if submitted:
    if not start_airport:
        st.error("Wprowadź lotnisko wylotu")
    else:
        st.session_state.current_page = 1

        anywhere_mode = not end_airport or end_airport.strip() == ""
        wp, wc, ww, ws = (w_p, w_c, w_w, w_s) if use_custom_weights else (0.25, 0.25, 0.25, 0.25)

        st.session_state.last_search_params = {
            "start_airport": start_airport,
            "end_airport": end_airport if not anywhere_mode else None,
            "days": get_days_between(date_from, date_to),
            "max_stops": max_stops,
            "min_score": min_score,
            "max_price": max_price,
            "max_duration": max_dur,
            "w_price": wp,
            "w_comfort": wc,
            "w_wifi": ww,
            "w_service": ws,
            "sort_by": sort_map[sort_by_label],
            "reverse": is_reverse,
        }

if st.session_state.last_search_params:
    params = st.session_state.last_search_params.copy()
    params["page"] = st.session_state.current_page
    params["page_size"] = PAGE_SIZE

    with st.spinner("Przeszukiwanie bazy grafowej..."):
        try:
            response = requests.get(API_URL, params=params)
            if response.status_code == 200:
                data = response.json()
                results = data.get("results", [])
                pagination = data.get("pagination", {})

                if not results:
                    st.warning("Nie znaleziono lotów dla tych kryteriów.")
                else:
                    anywhere_mode = not params.get("end_airport")

                    if anywhere_mode:
                        st.subheader(
                            f"Znaleziono {pagination['total_count']} propozycji lotów z {params['start_airport']} gdziekolwiek"
                        )
                    else:
                        st.subheader(
                            f"Znaleziono {pagination['total_count']} propozycji z {params['start_airport']} do {params['end_airport']}"
                        )

                    st.write(
                        f"📄 Strona {pagination['current_page']} z {pagination['total_pages']} "
                        f"(wyświetlane: {len(results)} z {pagination['total_count']} wyników)"
                    )

                    for i, flight in enumerate(results):
                        # Construct route using badges for better contrast
                        route_parts = []
                        for iata in flight["route"]:
                            route_parts.append(f'<span class="airport-badge">{iata}</span>')
                        route_html = '<span class="route-arrow">➔</span>'.join(route_parts)

                        wjp = flight["wjp"]
                        price = flight["total_price"]
                        duration = flight["total_duration"]
                        stops = flight["stopovers"]

                        with st.container():
                            st.markdown(
                                f"""
                                <div class="flight-card">
                                    <div style="display: flex; justify-content: space-between; align-items: center;">
                                        <div>
                                            <span class="wjp-badge">⭐ Score WJP: {wjp}</span>
                                            <div class="route-text" style="margin-top:10px;">{route_html}</div>
                                            <div style="color: #BDC3C7; margin-top: 5px;">Przesiadki: {stops} | Czas: {duration} min</div>
                                        </div>
                                        <div style="text-align: right;">
                                            <div class="price-tag">{price} €</div>
                                            <small style="color: #BDC3C7;">cena za całość</small>
                                        </div>
                                    </div>
                                </div>
                            """,
                                unsafe_allow_html=True,
                            )

                            with st.expander("Pokaż szczegóły segmentów i ocen linii"):
                                for idx, seg in enumerate(flight["segments"]):
                                    # Get full airport names
                                    start_iata = flight["route"][idx]
                                    end_iata = flight["route"][idx + 1]

                                    start_info = airport_map.get(start_iata, {})
                                    end_info = airport_map.get(end_iata, {})

                                    start_name = start_info.get("name", "Lotnisko")
                                    end_name = end_info.get("name", "Lotnisko")

                                    st.markdown(f"**Segment {idx + 1}: {seg['airline']}**")
                                    st.caption(f"🛫 {start_name} ({start_iata})  ➔  🛬 {end_name} ({end_iata})")

                                    c1, c2, c3, c4 = st.columns(4)
                                    c1.metric("Komfort", f"{seg['comfort']}/5")
                                    c2.metric("Wi-Fi", f"{seg['wifi']}/5")
                                    c3.metric("Obsługa", f"{seg['service']}/5")
                                    c4.metric("Jedzenie", f"{seg['food']}/5")

                                    # Map buttons
                                    m1, m2 = st.columns(2)
                                    with m1:
                                        if st.button(f"🗺️ Pokaż {start_iata} na mapie", key=f"map_{i}_{idx}_start"):
                                            st.session_state["selected_airport"] = start_iata
                                            st.switch_page("pages/1_Airport_Map.py")
                                    with m2:
                                        if st.button(f"🗺️ Pokaż {end_iata} na mapie", key=f"map_{i}_{idx}_end"):
                                            st.session_state["selected_airport"] = end_iata
                                            st.switch_page("pages/1_Airport_Map.py")

                                    st.divider()

                    st.divider()
                    col1, col2, col3, col4 = st.columns([1, 2, 1, 1])

                    with col1:
                        if st.button("← Poprzednia", disabled=not pagination["has_previous"]):
                            st.session_state.current_page -= 1
                            st.rerun()

                    with col2:
                        page_input = st.number_input(
                            "Strona",
                            min_value=1,
                            max_value=pagination["total_pages"],
                            value=pagination["current_page"],
                            label_visibility="collapsed",
                        )

                    with col3:
                        if st.button("Przejdź"):
                            if 1 <= page_input <= pagination["total_pages"]:
                                st.session_state.current_page = page_input
                                st.rerun()
                            else:
                                st.error(f"Numer strony musi być między 1 a {pagination['total_pages']}")

                    with col4:
                        if st.button("Następna →", disabled=not pagination["has_next"]):
                            st.session_state.current_page += 1
                            st.rerun()

            elif response.status_code == 500:
                st.markdown(
                    """
                    <div style="
                        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                        border-radius: 15px;
                        padding: 30px;
                        text-align: center;
                        box-shadow: 0 10px 30px rgba(0,0,0,0.3);
                        margin: 20px 0;
                    ">
                        <h2 style="color: white; margin: 0;"> Coś poszło nie tak</h2>
                        <p style="color: #f0f0f0; font-size: 16px; margin-top: 10px;">
                            Pojawił się problem techniczny. Spróbuj ponownie później.
                        </p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                st.error(f"Błąd serwera: {response.status_code}")
        except Exception as e:
            st.error(f"Błąd połączenia: {e}")
