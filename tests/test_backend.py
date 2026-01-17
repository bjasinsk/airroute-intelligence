from fastapi.testclient import TestClient

from tass.app.backend.main import app

client = TestClient(app)


def test_search_flights_custom_weights():
    response = client.get(
        "/search-flights/",
        params={
            "start_airport": "WAW",
            "end_airport": "AMS",
            "w_price": 0.8,
            "w_comfort": 0.1,
            "w_wifi": 0.05,
            "w_service": 0.05,
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert "results" in data


def test_search_flights_bad_airport():
    response = client.get(
        "/search-flights/",
        params={
            "start_airport": "BAD",
            "end_airport": "WAW",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["results"] == []


def test_search_flights_max_price_filter():
    limit = 1500
    response = client.get("/search-flights/", params={"start_airport": "WAW", "end_airport": "AMS", "max_price": limit})

    assert response.status_code == 200
    data = response.json()
    for flight in data["results"]:
        assert flight["total_price"] <= limit


def test_search_flights_sorting_price():
    response = client.get(
        "/search-flights/", params={"start_airport": "WAW", "end_airport": "AMS", "sort_by": "price", "reverse": False}
    )

    assert response.status_code == 200
    results = response.json()["results"]

    if len(results) > 1:
        prices = [r["total_price"] for r in results]
        assert prices == sorted(prices)


def test_search_flights_zero_weights():
    response = client.get(
        "/search-flights/",
        params={
            "start_airport": "WAW",
            "end_airport": "AMS",
            "w_price": 0,
            "w_comfort": 0,
            "w_wifi": 0,
            "w_service": 0,
        },
    )

    assert response.status_code == 200
    data = response.json()
    if data["results"]:
        assert "wjp" in data["results"][0]
        assert data["results"][0]["wjp"] >= 0


def test_search_flights_direct_only():
    response = client.get("/search-flights/", params={"start_airport": "WAW", "end_airport": "AMS", "max_stops": 0})

    assert response.status_code == 200
    for flight in response.json()["results"]:
        assert flight["stopovers"] == 0
        assert len(flight["route"]) == 2
