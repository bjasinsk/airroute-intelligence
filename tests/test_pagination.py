from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
import pytest

from tass.app.backend.main import app

client = TestClient(app)


@pytest.fixture
def mock_neo4j_driver():
    """Mock Neo4j driver to avoid database dependency in tests."""
    with patch("tass.app.backend.endpoints.GraphDatabase.driver") as mock_driver:
        yield mock_driver


def test_pagination_page_1(mock_neo4j_driver):
    """Test basic pagination - first page."""
    # Mock Neo4j responses
    mock_context = MagicMock()
    mock_neo4j_driver.return_value.__enter__.return_value = mock_context

    # Mock count query result (50 total results)
    count_record = MagicMock()
    count_record.__getitem__.return_value = 50
    mock_context.execute_query.side_effect = [
        ([count_record], None, None),  # COUNT query
        (
            [  # Results query - 25 items for page 1
                MagicMock(
                    data=lambda: {
                        "start": "WAW",
                        "end": "LHR",
                        "day": [1, 2, 3],
                        "price": 150.0,
                        "duration": 120.0,
                        "airline": "LO",
                    }
                )
            ]
            * 25,
            None,
            None,
        ),
    ]

    response = client.get("/search-flights/?start_airport=WAW&end_airport=LHR&page=1&page_size=25")

    assert response.status_code == 200
    data = response.json()
    assert len(data["results"]) == 25
    assert data["pagination"]["current_page"] == 1
    assert data["pagination"]["page_size"] == 25
    assert data["pagination"]["total_count"] == 50
    assert data["pagination"]["total_pages"] == 2
    assert data["pagination"]["has_next"] is True
    assert data["pagination"]["has_previous"] is False


def test_pagination_page_2(mock_neo4j_driver):
    """Test pagination - second page."""
    mock_context = MagicMock()
    mock_neo4j_driver.return_value.__enter__.return_value = mock_context

    # Mock count query result (50 total results)
    count_record = MagicMock()
    count_record.__getitem__.return_value = 50
    mock_context.execute_query.side_effect = [
        ([count_record], None, None),  # COUNT query
        (
            [  # Results query - 25 items for page 2
                MagicMock(
                    data=lambda: {
                        "start": "WAW",
                        "end": "CDG",
                        "day": [4, 5],
                        "price": 200.0,
                        "duration": 130.0,
                        "airline": "AF",
                    }
                )
            ]
            * 25,
            None,
            None,
        ),
    ]

    response = client.get("/search-flights/?start_airport=WAW&end_airport=LHR&page=2&page_size=25")

    assert response.status_code == 200
    data = response.json()
    assert len(data["results"]) == 25
    assert data["pagination"]["current_page"] == 2
    assert data["pagination"]["total_pages"] == 2
    assert data["pagination"]["has_next"] is False
    assert data["pagination"]["has_previous"] is True


def test_pagination_invalid_page_negative(mock_neo4j_driver):
    """Test edge case - negative page number returns 400."""
    response = client.get("/search-flights/?start_airport=WAW&end_airport=LHR&page=-1")

    assert response.status_code == 400
    assert "Page must be >= 1" in response.json()["detail"]


def test_pagination_invalid_page_zero(mock_neo4j_driver):
    """Test edge case - page 0 returns 400."""
    response = client.get("/search-flights/?start_airport=WAW&end_airport=LHR&page=0")

    assert response.status_code == 400
    assert "Page must be >= 1" in response.json()["detail"]


def test_pagination_page_exceeds_total(mock_neo4j_driver):
    """Test edge case - page number exceeds total pages, returns last page."""
    mock_context = MagicMock()
    mock_neo4j_driver.return_value.__enter__.return_value = mock_context

    # Mock count query result (30 total results = 2 pages)
    count_record = MagicMock()
    count_record.__getitem__.return_value = 30
    mock_context.execute_query.side_effect = [
        ([count_record], None, None),  # COUNT query
        (
            [  # Results query - returns last page (page 2)
                MagicMock(
                    data=lambda: {
                        "start": "WAW",
                        "end": "LHR",
                        "day": [1],
                        "price": 150.0,
                        "duration": 120.0,
                        "airline": "LO",
                    }
                )
            ]
            * 5,
            None,
            None,
        ),
    ]

    response = client.get("/search-flights/?start_airport=WAW&end_airport=LHR&page=999")

    assert response.status_code == 200
    data = response.json()
    # Should return page 2 (last valid page)
    assert data["pagination"]["current_page"] == 2
    assert data["pagination"]["total_pages"] == 2


def test_pagination_empty_results(mock_neo4j_driver):
    """Test edge case - no flights match the search criteria."""
    mock_context = MagicMock()
    mock_neo4j_driver.return_value.__enter__.return_value = mock_context

    # Mock empty results
    count_record = MagicMock()
    count_record.__getitem__.return_value = 0
    mock_context.execute_query.side_effect = [
        ([count_record], None, None),  # COUNT query returns 0
        ([], None, None),  # Results query returns empty
    ]

    response = client.get("/search-flights/?start_airport=XXX&end_airport=YYY")

    assert response.status_code == 200
    data = response.json()
    assert len(data["results"]) == 0
    assert data["pagination"]["total_count"] == 0
    assert data["pagination"]["total_pages"] == 1
    assert data["pagination"]["current_page"] == 1
    assert data["pagination"]["has_next"] is False
    assert data["pagination"]["has_previous"] is False


def test_pagination_invalid_page_size_negative(mock_neo4j_driver):
    """Test edge case - negative page_size returns 400."""
    response = client.get("/search-flights/?start_airport=WAW&end_airport=LHR&page_size=-1")

    assert response.status_code == 400
    assert "Page size must be between 1 and 100" in response.json()["detail"]


def test_pagination_invalid_page_size_too_large(mock_neo4j_driver):
    """Test edge case - page_size > 100 returns 400."""
    response = client.get("/search-flights/?start_airport=WAW&end_airport=LHR&page_size=101")

    assert response.status_code == 400
    assert "Page size must be between 1 and 100" in response.json()["detail"]
