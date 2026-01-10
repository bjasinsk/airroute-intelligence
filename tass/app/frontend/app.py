from datetime import date, timedelta
import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000/search-flights/")


# pomocnicza
def get_days_between(d_start, d_end):
    selected_days = set()
    delta = d_end - d_start

    for i in range(delta.days + 1):
        current_date = d_start + timedelta(days=i)
        selected_days.add(current_date.isoweekday())

    return list(selected_days)


st.set_page_config(page_title="Wyszukiwarka połączeń lotniczych", layout="centered")
st.title("Wyszukiwarka połączeń lotniczych")

st.divider()

with st.form("search_form"):
    col1, col2 = st.columns(2)
    with col1:
        start_airport = st.text_input("Lotnisko wylotu (IATA)", placeholder="np. WAW")
    with col2:
        end_airport = st.text_input("Lotnisko przylotu (IATA)", placeholder="np. POP")

    col3, col4 = st.columns(2)
    with col3:
        date_from = st.date_input("Data wylotu od", value=date.today())
    with col4:
        date_to = st.date_input("Data wylotu do", value=date.today() + timedelta(days=7))

    st.subheader("Filtry twarde (Hard Filters) ")
    f_col1, f_col2, f_col3, f_col4 = st.columns(4)
    with f_col1:
        max_stops = st.select_slider("Max przesiadek", options=[0, 1, 2, 3], value=2)
    with f_col2:
        min_score = st.slider("Min. ocena linii", 0.0, 5.0, 0.0)
    with f_col3:
        max_price = st.number_input("Max cena (€)", value=2000)
    with f_col4:
        max_dur = st.number_input("Max czas (min)", value=1440)

    st.subheader("Preferencje jakościowe (WJP) ")
    w_price = st.slider("Ważność niskiej ceny", 0.0, 1.0, 0.5)
    w_comfort = st.slider("Ważność komfortu", 0.0, 1.0, 0.5)

    submitted = st.form_submit_button("Szukaj najlepszego połączenia")

if submitted:
    if start_airport and end_airport:
        days_to_search = get_days_between(date_from, date_to)

        # DODANO: Przekazywanie wag i czasu do API
        params = {
            "start_airport": start_airport,
            "end_airport": end_airport,
            "days": days_to_search,
            "max_stops": max_stops,
            "min_score": min_score,
            "max_price": max_price,
            "max_duration": max_dur,
            "w_price": w_price,
            "w_comfort": w_comfort,
        }

        response = requests.get(
            API_URL,
            params=params,
        )

        if response.status_code == 200:
            results = response.json().get("results", [])

            if results:
                output_data = []
                for flight in results:
                    route_display = " -> ".join(flight.get("route", []))

                    # DODANO: Wyciąganie nazw linii z segmentów
                    airlines_list = [seg["airline"] for seg in flight.get("segments", [])]

                    output_data.append(
                        {
                            "WJP (Jakość)": flight.get("wjp"),  # Wyświetlamy ocenę jakości
                            "Trasa": route_display,
                            "Przesiadki": flight.get("stopovers"),
                            "Linie": ", ".join(airlines_list),
                            "Cena (€)": flight.get("total_price"),
                            "Czas (min)": flight.get("total_duration"),
                        }
                    )

                st.dataframe(output_data, width="stretch")
            else:
                st.info("Brak połączeń spełniających kryteria.")
        elif response.status_code == 404:
            st.error("Nie znaleziono takich połączeń.")
