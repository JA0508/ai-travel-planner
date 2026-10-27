from datetime import time
from unittest.mock import patch

import pytest

from app.core.scheduler import FreeSlot, Scheduler, SchedulingError, TimeWindow
from app.schemas import HotelStay, NormalizedPOI, POIType, TimeBlockType, PlanningAnchorSource


def poi(name="visit", duration=75, **updates):
    return NormalizedPOI(name=name, city="杭州", type=POIType.SCENIC,
                         latitude=30.2, longitude=120.1,
                         duration_minutes=duration, profile={"visit_style": "museum", "best_time_blocks": ["afternoon"], "typical_duration_minutes": duration, "intensity": "light"}, **updates)


def route(seconds=1320, missing=False):
    return dict(scheduling_duration_s=seconds, duration_s=None if missing else seconds,
                distance_m=None if missing else 1600, data_status="unavailable" if missing else "confirmed",
                provider=None if missing else "amap")


def fill(slots, fixed=None, visits=None, seconds=1320, missing=False):
    scheduler = Scheduler()
    with patch.object(scheduler, "estimate_city_travel_info", return_value=route(seconds, missing)):
        return scheduler.fill_flexible_items(
            visits or [poi()], HotelStay(name="起点", city="杭州", latitude=30.2, longitude=120.1),
            False, None, None, None, slots, {1: fixed or []})[0][1]


def slot(start, end, block=TimeBlockType.AFTERNOON):
    return FreeSlot(1, block, start, end)


def test_visit_and_transport_must_both_fit():
    assert fill([slot(time(13), time(14, 15))]) == []


def test_transport_shifts_visit_and_rounds_seconds_up():
    items = fill([slot(time(13), time(17))], seconds=1321)
    assert (items[0].start_time, items[0].end_time) == (time(13, 23), time(14, 38))


def test_unknown_route_reserves_estimate_without_confirming_fact():
    items = fill([slot(time(13), time(17))], missing=True)
    assert items[0].start_time == time(13, 22)
    assert items[0].travel_duration_s is None


def test_fixed_successor_requires_outbound_travel():
    scheduler = Scheduler()
    fixed, _ = scheduler.place_fixed_items(
        [poi("预约", 120, fixed_day=1, fixed_time_start=time(14), fixed_time_end=time(16))],
        {1: [TimeWindow(1, TimeBlockType.AFTERNOON, time(13), time(17))]})
    items = fill([slot(time(13), time(14))], fixed[1], [poi(duration=30)])
    assert [item.name for item in items] == ["预约"]


def test_cross_block_predecessor_remains_actual_previous_place():
    scheduler = Scheduler()
    fixed, _ = scheduler.place_fixed_items(
        [poi("上午活动", 60, fixed_day=1, fixed_time_start=time(11), fixed_time_end=time(12))],
        {1: [TimeWindow(1, TimeBlockType.MORNING, time(9), time(12))]})
    items = fill([slot(time(13), time(17))], fixed[1])
    assert items[1].travel_from_name == "上午活动"
    assert items[1].start_time == time(13, 22)


def test_two_fixed_events_with_insufficient_transfer_gap_are_rejected():
    scheduler = Scheduler()
    fixed, _ = scheduler.place_fixed_items(
        [poi("预约A", 60, fixed_day=1, fixed_time_start=time(13), fixed_time_end=time(14)),
         poi("预约B", 60, fixed_day=1, fixed_time_start=time(14, 10), fixed_time_end=time(15, 10))],
        {1: [TimeWindow(1, TimeBlockType.AFTERNOON, time(13), time(17))]})
    with pytest.raises(SchedulingError, match="cannot reach fixed event"):
        fill([], fixed[1])
    assert [(item.start_time, item.end_time) for item in fixed[1]] == [
        (time(13), time(14)), (time(14, 10), time(15, 10))]


def test_missing_scheduling_estimate_is_not_zero():
    with pytest.raises(SchedulingError, match="unavailable"):
        fill([slot(time(13), time(17))], seconds=None, missing=True)


def test_consecutive_visits_each_reserve_transfer():
    items = fill([slot(time(13), time(17))], visits=[poi("A", 30), poi("B", 30)])
    assert [(item.start_time, item.end_time) for item in items] == [
        (time(13, 22), time(13, 52)), (time(14, 14), time(14, 44))]


def test_day_only_constraints_allow_clock_movement_but_preserve_day():
    scheduler = Scheduler()
    with patch.object(scheduler, "estimate_city_travel_info", return_value=route()):
        result = scheduler.build_schedule(
            [poi("A", 30, fixed_day=2), poi("B", 30, fixed_day=2)], [],
            HotelStay(name="起点", city="杭州", latitude=30.2, longitude=120.1),
            PlanningAnchorSource(source_type="provided_hotel", source_name="起点"), trip_days=2)
    items = [item for day in result.days for block in day.blocks for item in block.items]
    assert len(items) == 2
    assert all(item.day == 2 for item in items)
    assert items[1].start_time.hour * 60 + items[1].start_time.minute >= items[0].end_time.hour * 60 + items[0].end_time.minute + 22


def test_auto_days_stops_when_visit_plus_transfer_never_fits():
    scheduler = Scheduler()
    original = scheduler.create_day_windows
    def bounded_windows(days, availability):
        assert days <= 60, "unbounded scheduling retry"
        return original(days, availability)
    with patch.object(scheduler, "estimate_city_travel_info", return_value=route()), patch.object(
        scheduler, "create_day_windows", side_effect=bounded_windows
    ), pytest.raises(SchedulingError):
        scheduler.build_schedule(
            [poi(duration=240)], [],
            HotelStay(name="起点", city="杭州", latitude=30.2, longitude=120.1),
            PlanningAnchorSource(source_type="provided_hotel", source_name="起点"))


def test_hard_day_visit_precedes_unrestricted_visit():
    from app.schemas import AvailabilityWindow, ScheduledPOISourceType
    scheduler = Scheduler()
    with patch.object(scheduler, "estimate_city_travel_info", return_value=route()):
        result = scheduler.build_schedule(
            [poi("A", 60), poi("Z", 60, fixed_day=1)], [],
            HotelStay(name="起点", city="杭州", latitude=30.2, longitude=120.1),
            PlanningAnchorSource(source_type="provided_hotel", source_name="起点"),
            trip_days=2, availability_windows=[
                AvailabilityWindow(day=day, available_start="13:00", available_end="14:30")
                for day in (1, 2)])
    items = [item for day in result.days for block in day.blocks for item in block.items]
    assert [(item.name, item.day) for item in items] == [("Z", 1), ("A", 2)]
    assert items[0].source_type == ScheduledPOISourceType.USER_FIXED
