import ast
from datetime import datetime
import re
from typing import Any, Dict, List, Optional, Tuple

from loguru import logger
from neo4j import GraphDatabase
import pandas as pd
from tqdm import tqdm

from tass.config import INTERIM_DATA_DIR, NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USERNAME, PROJ_ROOT
from tass.domain.Airline import Airline
from tass.domain.Airport import Airport
from tass.domain.Review import Review
from tass.domain.Route import Route

OCENA_DIR = PROJ_ROOT / "tass" / "modeling" / "ocena"
AIRLINES_STATS_PATH = OCENA_DIR / "airlines_ocena.csv"
ROUTES_PATH = OCENA_DIR / "european_routes_with_matched_scores.csv"
REVIEWS_PATH = OCENA_DIR / "zmapowany.csv"
AIRPORTS_METADATA_PATH = INTERIM_DATA_DIR / "lotniska_miasto_iata.csv"


def clean_float(val: Any) -> Optional[float]:
    if pd.isna(val):
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


def parse_review_date(date_str: Any) -> Optional[datetime]:
    if pd.isna(date_str):
        return None
    try:
        # Expected format: "11th November 2019"
        # We can remove 'st', 'nd', 'rd', 'th' from the day part to make it parseable
        cleaned_date = re.sub(r"(\d+)(st|nd|rd|th)", r"\1", str(date_str))
        return datetime.strptime(cleaned_date, "%d %B %Y")
    except (ValueError, TypeError):
        return None


def load_airlines_stats() -> Dict[str, Dict[str, Optional[float]]]:
    """Loads aggregated airline stats from CSV."""
    if not AIRLINES_STATS_PATH.exists():
        logger.warning(f"Airlines stats file not found at {AIRLINES_STATS_PATH}")
        return {}

    df = pd.read_csv(AIRLINES_STATS_PATH)
    stats_map = {}

    # Map CSV columns to Airline fields
    # CSV: Airline,Seat Comfort,Cabin Staff Service,Food & Beverages,Inflight Entertainment,Ground Service,Wifi & Connectivity,Value For Money,Recommended,Review
    # Review column seems to be a count or score, usually we map 'Recommended' (percentage) and 'Review' (count?) or 'Final_Score' from other file?
    # The plan mentioned 'overall_score'. airlines_ocena.csv doesn't seem to have 'overall_score' explicitly named, maybe calculate it or skip?
    # We will map what matches.

    for _, row in df.iterrows():
        name = row.get("Airline")
        if not name:
            continue

        stats_map[name] = {
            "seat_comfort": clean_float(row.get("Seat Comfort")),
            "staff_service": clean_float(row.get("Cabin Staff Service")),
            "food_beverages": clean_float(row.get("Food & Beverages")),
            "inflight_entertainment": clean_float(row.get("Inflight Entertainment")),
            "ground_service": clean_float(row.get("Ground Service")),
            "wifi_connectivity": clean_float(row.get("Wifi & Connectivity")),
            "value_money": clean_float(row.get("Value For Money")),
            "recommended": clean_float(row.get("Recommended")),
            # "overall_score": ??? - not clearly in this CSV, maybe implied or calculated elsewhere. Leaving None.
        }
    return stats_map


def load_reviews() -> Dict[Tuple[str, str, str], List[Review]]:
    """Loads reviews and groups them by (Origin, Dest, Airline)."""
    if not REVIEWS_PATH.exists():
        logger.warning(f"Reviews file not found at {REVIEWS_PATH}")
        return {}

    df = pd.read_csv(REVIEWS_PATH)
    reviews_map = {}

    # CSV: Airline, ..., Origin_IATA, Destination_IATA, Via_IATA, ... ratings...

    for _, row in df.iterrows():
        origin = row.get("Origin_IATA")
        dest = row.get("Destination_IATA")
        airline_name = row.get("Airline")

        if not (origin and dest and airline_name):
            continue

        key = (origin, dest, airline_name)
        if key not in reviews_map:
            reviews_map[key] = []

        # Create Review object
        # Review.py fields: match with CSV columns
        # Assuming Review has fields for ratings matching Airline stats
        review = Review(
            text=str(row.get("Review", "")),
            airline=airline_name,
            origin=origin,
            destination=dest,
            via=row.get("Via_IATA") if pd.notna(row.get("Via_IATA")) else None,
            rating=clean_float(row.get("Value For Money")),
            date=parse_review_date(row.get("Date")),
            seat_comfort=clean_float(row.get("Seat Comfort")),
            staff_service=clean_float(row.get("Cabin Staff Service")),
            food_beverages=clean_float(row.get("Food & Beverages")),
            inflight_entertainment=clean_float(row.get("Inflight Entertainment")),
            ground_service=clean_float(row.get("Ground Service")),
            wifi_connectivity=clean_float(row.get("Wifi & Connectivity")),
            value_money=clean_float(row.get("Value For Money")),
            recommended=str(row.get("Recommended")).lower() in ("yes", "true", "1")
            if pd.notna(row.get("Recommended"))
            else False,
        )
        reviews_map[key].append(review)

    return reviews_map


def load_airports_metadata() -> Dict[str, str]:
    """Loads airport names from processed metadata."""
    if not AIRPORTS_METADATA_PATH.exists():
        logger.warning(f"Airports metadata not found at {AIRPORTS_METADATA_PATH}")
        return {}

    df = pd.read_csv(AIRPORTS_METADATA_PATH)
    # Name,City,Country,IATA
    return {row["IATA"]: row["Name"] for _, row in df.iterrows() if pd.notna(row.get("IATA"))}


def load_data() -> Tuple[List[Airport], List[Route]]:
    logger.info("Loading data...")

    airline_stats = load_airlines_stats()
    reviews_map = load_reviews()
    airport_names = load_airports_metadata()

    routes_df = pd.read_csv(ROUTES_PATH)

    routes: List[Route] = []
    airports_dict: Dict[str, Airport] = {}  # IATA -> Airport

    def get_or_create_airport(iata, city, country, lat, lon, name_hint=None):
        if iata not in airports_dict:
            name = airport_names.get(iata, name_hint or f"Airport {iata}")
            airports_dict[iata] = Airport(
                name=name, city=city, country=country, iata=iata, latitude=clean_float(lat), longitude=clean_float(lon)
            )
        return airports_dict[iata]

    for _, row in tqdm(routes_df.iterrows(), total=len(routes_df), desc="Processing routes"):
        origin_iata = row.get("iata_from")
        dest_iata = row.get("iata_to")

        if not (origin_iata and dest_iata):
            continue

        # Origin Airport
        origin = get_or_create_airport(
            origin_iata,
            row.get("departure_city"),
            row.get("departure_country"),
            row.get("departure_latitude"),
            row.get("departure_longitude"),
            f"{row.get('departure_city')} Airport",
        )

        # Destination Airport
        dest = get_or_create_airport(
            dest_iata,
            row.get("arrival_airport_city_name"),  # or arrival_airport_city_name_en
            row.get("arrival_airport_country"),
            row.get("arrival_latitude"),
            row.get("arrival_longitude"),
            row.get("arrival_airport_name"),
        )

        # Parse Airlines
        airlineroutes_str = row.get("airlineroutes")
        try:
            airlines_data = ast.literal_eval(airlineroutes_str) if isinstance(airlineroutes_str, str) else []
        except (ValueError, SyntaxError):
            airlines_data = []

        # Parse days
        days = []
        for i in range(1, 8):
            day_val = row.get(f"day{i}")
            if isinstance(day_val, str) and day_val.lower() in ("yes", "true", "1"):
                days.append(i)
            elif day_val is True or day_val == 1:
                days.append(i)

        route_price = clean_float(row.get("price"))
        route_duration = clean_float(row.get("common_duration"))
        route_flights_per_week = clean_float(row.get("flights_per_week"))
        route_score = clean_float(row.get("Route_Score"))

        # For each airline operating this route
        for ad in airlines_data:
            # Structure: {'airline': {'ICAO': '...', 'name': '...', ...}}
            # Some entries might be direct properties if structure varies, but sample showed nested 'airline' dict
            airline_info = ad.get("airline", {})
            if not airline_info:
                # fallback if structure is different
                airline_info = ad

            icao = airline_info.get("ICAO") or airline_info.get("id")  # fallback
            name = airline_info.get("name") or airline_info.get("carrier_name")

            if not icao:
                continue  # Cannot link without ID/ICAO

            # Create Airline Object
            # Check if we have stats
            stats = airline_stats.get(name, {})

            airline_obj = Airline(
                name=name or str(icao),
                icao=str(icao),
                seat_comfort=stats.get("seat_comfort"),
                staff_service=stats.get("staff_service"),
                food_beverages=stats.get("food_beverages"),
                inflight_entertainment=stats.get("inflight_entertainment"),
                ground_service=stats.get("ground_service"),
                wifi_connectivity=stats.get("wifi_connectivity"),
                value_money=stats.get("value_money"),
                recommended=stats.get("recommended"),
                overall_score=stats.get("overall_score"),
            )

            # Find reviews
            # Key: (origin, dest, airline_name)
            # We assume airline name in reviews matches 'name' here
            key = (origin_iata, dest_iata, name)
            route_reviews = reviews_map.get(key, [])

            # Create Route
            route = Route(
                origin=origin,
                destination=dest,
                via=None,  # Assuming direct for now as per CSV structure
                airline=airline_obj,
                days=days,
                reviews=route_reviews,
                price=route_price,
                duration=route_duration,
                distance=None,  # Could calculate using lat/lon but skipping for now as per plan
                flights_per_week=route_flights_per_week,
                score=route_score,
            )
            routes.append(route)

    return list(airports_dict.values()), routes


def main(airports: list[Airport], routes: list[Route]):
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)) as driver:
        driver.verify_connectivity()
        logger.info("Connection established.")

        # 1. Create Airports
        logger.info(f"Creating {len(airports)} airports")
        # Use batched operations for efficiency if list is huge, but loop is fine for now
        for airport in tqdm(airports, total=len(airports), desc="Creating Airports"):
            driver.execute_query(
                """
                MERGE (a:Airport {iata: $iata})
                SET a.name = $name, 
                    a.city = $city, 
                    a.country = $country,
                    a.latitude = $latitude,
                    a.longitude = $longitude
                """,
                name=airport.name,
                iata=airport.iata,
                city=airport.city,
                country=airport.country,
                latitude=airport.latitude,
                longitude=airport.longitude,
                database_=NEO4J_DATABASE,
            )

        # 2. Create Airlines
        # Extract unique airlines from routes to ensure they exist before linking
        unique_airlines = {}
        for route in routes:
            if route.airline.icao not in unique_airlines:
                unique_airlines[route.airline.icao] = route.airline

        logger.info(f"Creating {len(unique_airlines)} airlines")

        for airline in tqdm(unique_airlines.values(), total=len(unique_airlines), desc="Creating Airlines"):
            driver.execute_query(
                """
                MERGE (a:Airline {icao: $icao})
                SET a.name = $name,
                    a.seat_comfort = $seat_comfort,
                    a.staff_service = $staff_service,
                    a.food_beverages = $food_beverages,
                    a.inflight_entertainment = $inflight_entertainment,
                    a.ground_service = $ground_service,
                    a.wifi_connectivity = $wifi_connectivity,
                    a.value_money = $value_money,
                    a.recommended = $recommended,
                    a.overall_score = $overall_score
                """,
                icao=airline.icao,
                name=airline.name,
                seat_comfort=airline.seat_comfort,
                staff_service=airline.staff_service,
                food_beverages=airline.food_beverages,
                inflight_entertainment=airline.inflight_entertainment,
                ground_service=airline.ground_service,
                wifi_connectivity=airline.wifi_connectivity,
                value_money=airline.value_money,
                recommended=airline.recommended,
                overall_score=airline.overall_score,
                database_=NEO4J_DATABASE,
            )

        # 3. Create Routes
        logger.info(f"Creating {len(routes)} routes")
        for route in tqdm(routes, total=len(routes), desc="Creating Routes"):
            # MERGE relationships to avoid duplicates if run multiple times
            # Note: Using CREATE for relationship usually, but MERGE prevents duplicates.
            # However, properties might change. Let's use MERGE on start/end nodes and MERGE on rel.

            driver.execute_query(
                """
                MATCH (origin:Airport {iata: $origin}), (destination:Airport {iata: $destination}), 
                    (airline:Airline {icao: $airline})
                MERGE (origin)-[r:FLIGHTS {airline_icao: $airline}]->(destination)
                SET r.days = $days,
                    r.price = $price,
                    r.duration = $duration,
                    r.distance = $distance,
                    r.flights_per_week = $flights_per_week,
                    r.score = $score,
                    r.reviews_count = $reviews_count
                MERGE (origin)-[:OPERATED_BY]->(airline)
                MERGE (destination)-[:OPERATED_BY]->(airline)
                """,
                origin=route.origin.iata,
                destination=route.destination.iata,
                airline=route.airline.icao,
                days=route.days,
                price=route.price,
                duration=route.duration,
                distance=route.distance,
                flights_per_week=route.flights_per_week,
                score=route.score,
                reviews_count=len(route.reviews),
                database_=NEO4J_DATABASE,
            )

            # Note: Via airports logic is skipped as we assume direct routes from this dataset for now.
            # If via logic is needed, it would require `route.via` to be populated.

    logger.info("Database setup complete.")


if __name__ == "__main__":
    airports, routes = load_data()
    main(airports, routes)
