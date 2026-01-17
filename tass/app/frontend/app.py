from datetime import date

import requests
import streamlit as st

API_URL = "http://localhost:8000/search-flights/"
PAGE_SIZE = 25


def init_session_state():
    if "current_page" not in st.session_state:
        st.session_state.current_page = 1
    if "last_search_params" not in st.session_state:
        st.session_state.last_search_params = {}


def fetch_flights(start_airport: str, end_airport: str, page: int):
    return requests.get(
        API_URL,
        params={
            "start_airport": start_airport,
            "end_airport": end_airport,
            "page": page,
            "page_size": PAGE_SIZE,
        },
    )


def format_results(results):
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
    return output_data


def apply_search_submission(start_airport: str, end_airport: str, submitted: bool):
    if not submitted:
        return
    if start_airport and end_airport:
        st.session_state.current_page = 1
        st.session_state.last_search_params = {"start": start_airport, "end": end_airport}
    else:
        st.warning("Uzupełnij oba pola wyszukiwania.")


def render_header():
    st.set_page_config(page_title="Wyszukiwarka połączeń lotniczych", layout="centered")
    st.title("Wyszukiwarka połączeń lotniczych")
    st.divider()


def render_search_form():
    with st.form("search_form"):
        col1, col2 = st.columns(2)

        with col1:
            start_airport = st.text_input("Lotnisko wylotu", placeholder="skrót 3 literowy")

        with col2:
            end_airport = st.text_input("Lotnisko przylotu", placeholder="skrót 3 literowy")

        col3, col4 = st.columns(2)

        with col3:
            st.date_input("Data wylotu od", value=date.today())

        with col4:
            st.date_input("Data wylotu do", value=date.today())

        st.markdown("")
        submitted = st.form_submit_button("Szukaj")

    return start_airport, end_airport, submitted


def render_pagination_controls(pagination):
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


def render_results(results, pagination):
    st.write(
        f"Znaleziono {pagination['total_count']} połączeń, strona {pagination['current_page']} z {pagination['total_pages']}"
    )
    st.dataframe(format_results(results), use_container_width=True)
    render_pagination_controls(pagination)


def render_results_section():
    if not st.session_state.last_search_params:
        return

    st.subheader("Pasujące połączenia lotnicze:")
    response = fetch_flights(
        st.session_state.last_search_params["start"],
        st.session_state.last_search_params["end"],
        st.session_state.current_page,
    )

    if response.status_code == 200:
        data = response.json()
        results = data.get("results", [])
        pagination = data.get("pagination", {})

        if results:
            render_results(results, pagination)
        else:
            st.info("Brak bezpośrednich połączeń.")
    elif response.status_code == 400:
        st.error(f"Błąd parametrów: {response.json().get('detail', 'Nieprawidłowe parametry')}")
    else:
        st.error(f"Błąd backendu: {response.status_code} - {response.text}")


def main():
    init_session_state()
    render_header()
    start_airport, end_airport, submitted = render_search_form()
    apply_search_submission(start_airport, end_airport, submitted)
    render_results_section()


main()
