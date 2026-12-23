"""Immutable domain objects shared across services and UI."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Hall:
    name: str
    area: str
    latitude: float
    longitude: float
    price_per_head: int
    capacity: int
    facilities: tuple[str, ...]
    estimated: bool
    slug: str


@dataclass(frozen=True)
class HallMatch:
    hall: Hall
    distance_km: float
    total_cost: int


@dataclass(frozen=True)
class RatingSummary:
    average: float
    count: int
