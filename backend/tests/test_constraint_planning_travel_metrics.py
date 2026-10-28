"""Candidate traffic completeness must describe verified real-world legs."""
from types import SimpleNamespace

import pytest

from app.schemas.itinerary import DayAvailabilitySummary
from app.schemas.trip_compiler import TravelIntent
from app.services.constraint_planning import _metrics


def metrics_for(source_type="provided_hotel", statuses=("confirmed", "confirmed")):
    items = [SimpleNamespace(
        name=f"地点{index}", is_fixed=False, duration_minutes=60,
        travel_from_name="起点" if index == 0 else "地点0",
        travel_duration_s=600, travel_data_status=status, meal_route_evidence=None,
    ) for index, status in enumerate(statuses)]
    itinerary = SimpleNamespace(
        trip_days=1,
        planning_anchor_source=SimpleNamespace(source_type=source_type, source_name="起点"),
        days=[SimpleNamespace(day=1, availability_summary=DayAvailabilitySummary(),
                              blocks=[SimpleNamespace(items=items)])],
    )
    return _metrics(itinerary, TravelIntent(destination="杭州", trip_days=1))


@pytest.mark.parametrize("source_type", ["route_soft_anchor", "fallback_poi", "route_centroid"])
def test_internal_origin_does_not_make_candidate_fully_verified(source_type):
    metrics = metrics_for(source_type)
    assert metrics.travel_data_completeness == "partial"
    assert metrics.total_travel_minutes is None
    assert metrics.missing_travel_data is True
    assert metrics.daily_windows[0]["travel_minutes"] == 10


@pytest.mark.parametrize("status", [None, "estimated", "unavailable"])
def test_numeric_duration_without_confirmed_status_is_unknown(status):
    metrics = metrics_for(statuses=(status, "confirmed"))
    assert metrics.travel_data_completeness == "partial"
    assert metrics.total_travel_minutes is None
    assert metrics.daily_windows[0]["travel_minutes"] == 10


@pytest.mark.parametrize("source_type", ["provided_hotel", "arrival_anchor"])
def test_confirmed_real_origin_and_subsequent_leg_are_preserved(source_type):
    metrics = metrics_for(source_type)
    assert metrics.travel_data_completeness == "complete"
    assert metrics.total_travel_minutes == 20
    assert metrics.missing_travel_data is False


def test_absent_legs_are_missing_not_a_confirmed_zero():
    metrics = metrics_for(statuses=())
    assert metrics.travel_data_completeness == "missing"
    assert metrics.total_travel_minutes is None
    assert metrics.missing_travel_data is True
