"""Hall catalogue and search."""

import random
import re
from functools import lru_cache

from event_planner.data.halls import (AREA_COORDINATES, COMMON_CAPACITIES, COMMON_FACILITIES,
                                      COMMON_RATES, HALLS, LISTED_PRICES)
from event_planner.models import Hall, HallMatch
from event_planner.services.geo import haversine_km

# Spread halls that share an area by up to ~400 m so map markers don't overlap.
MARKER_SPREAD_DEGREES = 0.004


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _build_hall(name: str, area: str) -> Hall:
    base_lat, base_lon = AREA_COORDINATES[area]
    rnd = random.Random(name)
    listed_price = LISTED_PRICES.get(name)
    facility_rnd = random.Random(name + "fac")
    return Hall(
        name=name,
        area=area,
        latitude=round(base_lat + rnd.uniform(-MARKER_SPREAD_DEGREES, MARKER_SPREAD_DEGREES), 6),
        longitude=round(base_lon + rnd.uniform(-MARKER_SPREAD_DEGREES, MARKER_SPREAD_DEGREES), 6),
        price_per_head=listed_price or random.Random(name).choice(COMMON_RATES),
        capacity=random.Random(name + "cap").choice(COMMON_CAPACITIES),
        facilities=("AC Hall", "Parking") + tuple(facility_rnd.sample(COMMON_FACILITIES[2:], 3)),
        estimated=listed_price is None,
        slug=slugify(name),
    )


@lru_cache(maxsize=1)
def all_halls() -> tuple[Hall, ...]:
    return tuple(_build_hall(name, area) for name, area in HALLS)


def get_hall(name: str) -> Hall | None:
    return next((hall for hall in all_halls() if hall.name == name), None)


def search_halls(budget: int, guests: int, origin: tuple[float, float], max_distance_km: float,
                 only_listed: bool = False,
                 unavailable: frozenset[str] = frozenset()) -> list[HallMatch]:
    """Halls that fit budget, guests and distance; nearest first, then cheapest."""
    matches = []
    for hall in all_halls():
        if hall.capacity < guests or hall.name in unavailable:
            continue
        if only_listed and hall.estimated:
            continue
        total = hall.price_per_head * guests
        if total > budget:
            continue
        distance = haversine_km(origin, (hall.latitude, hall.longitude))
        if distance > max_distance_km:
            continue
        matches.append(HallMatch(hall=hall, distance_km=round(distance, 1), total_cost=total))
    return sorted(matches, key=lambda m: (m.distance_km, m.hall.price_per_head))


def budget_plan(budget: int) -> list[tuple[str, int, float]]:
    """Suggested split of the total budget: (category, percent, amount)."""
    split = (("Venue + Food", 60), ("Decoration", 15), ("Photography / Video", 10),
             ("Cards + Misc", 5), ("Emergency Reserve", 10))
    return [(label, pct, budget * pct / 100) for label, pct in split]
