from datetime import date

import requests
import streamlit as st

st.set_page_config(page_title="Wyszukiwarka połączeń lotniczych", layout="centered")
st.title("Wyszukiwarka połączeń lotniczych")

st.divider()

# Initialize session state
if "current_page" not in st.session_state:
    st.session_state.current_page = 1
if "last_search_params" not in st.session_state:
    st.session_state.last_search_params = {}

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


# Handle form submission
if "submitted" in locals() and submitted:
    if start_airport and end_airport:
        # Reset to page 1 on new search
        st.session_state.current_page = 1
        st.session_state.last_search_params = {"start": start_airport, "end": end_airport}
    else:
        st.warning("Uzupełnij oba pola wyszukiwania.")

# Display results if we have search parameters
if st.session_state.last_search_params:
    st.subheader("Pasujące połączenia lotnicze:")
    params = st.session_state.last_search_params.copy()
    params["page"] = st.session_state.current_page
    params["page_size"] = 25

    response = requests.get(
        "http://localhost:8000/search-flights/",
        params={
            "start_airport": params["start"],
            "end_airport": params["end"],
            "page": params["page"],
            "page_size": params["page_size"],
        },
    )

    if response.status_code == 200:
        data = response.json()
        results = data.get("results", [])
        pagination = data.get("pagination", {})

        if results:
            # Display results summary
            st.write(
                f"Znaleziono {pagination['total_count']} połączeń, strona {pagination['current_page']} z {pagination['total_pages']}"
            )

            # Display results table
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

            st.dataframe(output_data, use_container_width=True)

            # Pagination controls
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
        else:
            st.info("Brak bezpośrednich połączeń.")
    elif response.status_code == 400:
        st.error(f"Błąd parametrów: {response.json().get('detail', 'Nieprawidłowe parametry')}")
    else:
        st.error(f"Błąd backendu: {response.status_code} - {response.text}")
