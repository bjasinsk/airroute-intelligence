from datetime import date, timedelta
import os

import requests
import streamlit as st

# --- KONFIGURACJA STRONY ---
st.set_page_config(page_title="SkyFinder | Wyszukiwarka Lotów", layout="wide", page_icon="✈️")

# --- CUSTOM CSS DLA WYGLĄDU ---
st.markdown(
    """
    <style>
    .flight-card {
        background-color: #1E2129;
        border-radius: 10px;
        padding: 20px;
        margin-bottom: 15px;
        border-left: 5px solid #007BFF;
        transition: transform 0.2s;
    }
    .flight-card:hover {
        transform: scale(1.01);
        border-left: 5px solid #00D1FF;
    }
    .price-tag {
        font-size: 24px;
        font-weight: bold;
        color: #2ECC71;
    }
    .wjp-badge {
        background-color: #007BFF;
        color: white;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 14px;
    }
    .route-text {
        font-size: 18px;
        font-weight: 500;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- LOGIKA POMOCNICZA ---
API_URL = os.getenv("API_URL", "http://localhost:8000/search-flights/")


def get_days_between(d_start, d_end):
    selected_days = set()
    delta = d_end - d_start
    for i in range(delta.days + 1):
        current_date = d_start + timedelta(days=i)
        selected_days.add(current_date.isoweekday())
    return list(selected_days)


sort_map = {"WJP (Ranking)": "wjp", "Najniższa Cena": "price", "Najkrótszy Czas": "duration"}

# --- HEADER ---
st.title("✈️ SkyFinder")
st.markdown("### Znajdź idealne połączenie lotnicze oparte na grafie Neo4j")
st.divider()

# --- PANEL SORTOWANIA (Nad formularzem, szybki dostęp) ---
c_s1, c_s2, c_s3 = st.columns([2, 1, 2])
with c_s1:
    sort_by_label = st.selectbox("🎯 Priorytet sortowania", options=list(sort_map.keys()))
with c_s2:
    st.write("")  # Spacer
    st.write("")  # Spacer
    is_reverse = st.checkbox("Sortuj malejąco", value=(sort_by_label == "WJP (Ranking)"))

# --- FORMULARZ WYSZUKIWANIA ---
with st.container(border=True):
    with st.form("search_form", border=False):
        # Linia 1: Skąd - Dokąd - Daty
        col_a, col_b, col_c, col_d = st.columns(4)
        with col_a:
            start_airport = st.text_input("🛫 Wylot (IATA)", placeholder="np. WAW").upper()
        with col_b:
            end_airport = st.text_input("🛬 Przylot (IATA)", placeholder="np. POP").upper()
        with col_c:
            date_from = st.date_input("📅 Od", date.today())
        with col_d:
            date_to = st.date_input("📅 Do", date.today() + timedelta(days=7))

        # Linia 2: Filtry twarde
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

        # Linia 3: Wagi (Expander)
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

        # Przycisk na środku
        _, btn_col, _ = st.columns([2, 1, 2])
        with btn_col:
            submitted = st.form_submit_button("🔍 SZUKAJ POŁĄCZEŃ", use_container_width=True)

# --- WYNIKI ---
if submitted:
    if not (start_airport and end_airport):
        st.error("Wprowadź kody lotnisk!")
    else:
        # Przygotowanie wag
        wp, wc, ww, ws = (w_p, w_c, w_w, w_s) if use_custom_weights else (0.3, 0.3, 0.2, 0.2)

        params = {
            "start_airport": start_airport,
            "end_airport": end_airport,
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

        with st.spinner("Przeszukiwanie bazy grafowej..."):
            try:
                response = requests.get(API_URL, params=params)
                if response.status_code == 200:
                    results = response.json().get("results", [])
                    if not results:
                        st.warning("Nie znaleziono lotów dla tych kryteriów.")
                    else:
                        st.subheader(f"✅ Znaleziono {len(results)} propozycji")

                        for flight in results:
                            # Renderowanie karty lotu
                            route = " ➔ ".join(flight["route"])
                            wjp = flight["wjp"]
                            price = flight["total_price"]
                            duration = flight["total_duration"]
                            stops = flight["stopovers"]

                            # Kontener karty
                            with st.container():
                                st.markdown(
                                    f"""
                                    <div class="flight-card">
                                        <div style="display: flex; justify-content: space-between; align-items: center;">
                                            <div>
                                                <span class="wjp-badge">⭐ Score WJP: {wjp}</span>
                                                <div class="route-text" style="margin-top:10px;">{route}</div>
                                                <div style="color: #BDC3C7;">Przesiadki: {stops} | Czas: {duration} min</div>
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

                                # Detale w expanderze pod kartą
                                with st.expander("Pokaż szczegóły segmentów i ocen linii"):
                                    for idx, seg in enumerate(flight["segments"]):
                                        st.write(f"**Segment {idx + 1}: {seg['airline']}**")
                                        c1, c2, c3, c4 = st.columns(4)
                                        c1.metric("Komfort", f"{seg['comfort']}/5")
                                        c2.metric("Wi-Fi", f"{seg['wifi']}/5")
                                        c3.metric("Obsługa", f"{seg['service']}/5")
                                        c4.metric("Jedzenie", f"{seg['food']}/5")
                else:
                    st.error(f"Błąd serwera: {response.status_code}")
            except Exception as e:
                st.error(f"Błąd połączenia: {e}")
