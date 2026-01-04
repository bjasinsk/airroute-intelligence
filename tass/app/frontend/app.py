from datetime import date

import requests
import streamlit as st

st.set_page_config(page_title="Wyszukiwarka połączeń lotniczych", layout="centered")
st.title("Wyszukiwarka połączeń lotniczych")

st.divider()

with st.form("search_form"):
    col1, col2 = st.columns(2)

    with col1:
        start_airport = st.text_input("Lotnisko wylotu", placeholder="skrót 3 literowy")

    with col2:
        end_airport = st.text_input("Lotnisko przylotu", placeholder="skrót 3 literowy")

    col3, col4 = st.columns(2)

    with col3:
        date_from = st.date_input("Data wylotu od", value=date.today())

    with col4:
        date_to = st.date_input("Data wylotu do", value=date.today())

    st.markdown("")
    submitted = st.form_submit_button("Szukaj")


if "submitted" in locals() and submitted:
    st.subheader("Pasujące połączenia lotnicze:")
    if start_airport and end_airport:
        response = requests.get(
            "http://localhost:8000/search-flights/", params={"start_airport": start_airport, "end_airport": end_airport}
        )
        if response.status_code == 200:
            results = response.json().get("results", [])

            if results:
                output_data = []

                for flight in results:
                    output_data.append(
                        {
                            "Lotnisko wylotu": flight.get("start"),
                            "Lotnisko przylotu": flight.get("end"),
                            "Linia lotnicza": flight.get("airline"),
                            "Cena": flight.get("price"),
                            "Czas lotu": flight.get("duration"),
                        }
                    )

                st.dataframe(
                    output_data,
                    use_container_width=True,
                )
            else:
                st.info("Brak bezpośrednich połączeń.")
        else:
            st.error(f"Błąd backendu: {response.status_code} - {response.text}")
    else:
        st.warning("Uzupełnij oba pola wyszukiwania.")
