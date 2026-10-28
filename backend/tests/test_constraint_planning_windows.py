"""Regression coverage for candidate slack against scheduler-owned windows."""
from datetime import time
from types import SimpleNamespace
import unittest

from app.schemas.itinerary import DayAvailabilitySummary, RemainingBlockWindow
from app.schemas.trip_compiler import TravelIntent
from app.services.constraint_planning import _metrics


def day(number, summary, activity_minutes=0):
    items = [] if not activity_minutes else [SimpleNamespace(
        name="外滩", is_fixed=False, duration_minutes=activity_minutes,
        travel_from_name=None, meal_route_evidence=None,
    )]
    return SimpleNamespace(day=number, availability_summary=summary,
                           blocks=[SimpleNamespace(items=items)])


def available(start, end):
    return DayAvailabilitySummary(was_trimmed=True, effective_start=start, effective_end=end,
        remaining_blocks=[RemainingBlockWindow(block_type="morning", start_time=start, end_time=end)])


class ConstraintPlanningWindowTests(unittest.TestCase):
    def test_sh_late_arrival_empty_day_and_two_hour_day_do_not_claim_600_minutes(self):
        itinerary = SimpleNamespace(trip_days=2, planning_anchor_source=None, days=[
            day(1, DayAvailabilitySummary(was_trimmed=True)),
            day(2, available(time(10), time(12)), 60),
        ])
        metrics = _metrics(itinerary, TravelIntent(destination="上海", trip_days=2))
        self.assertEqual([w["available_window_minutes"] for w in metrics.daily_windows], [0, 120])
        self.assertEqual([w["slack_minutes"] for w in metrics.daily_windows], [0, 60])
        self.assertEqual(metrics.minimum_daily_slack_minutes, 0)
        self.assertEqual(metrics.free_buffer_minutes, 60)

    def test_each_days_intersected_summary_is_authoritative(self):
        itinerary = SimpleNamespace(trip_days=3, planning_anchor_source=None, days=[
            day(1, available(time(18), time(20)), 60),
            day(2, available(time(10), time(17)), 120),
            day(3, available(time(10), time(14, 30)), 60),
        ])
        metrics = _metrics(itinerary, TravelIntent(destination="重庆", trip_days=3))
        self.assertEqual([w["available_window_minutes"] for w in metrics.daily_windows], [120, 420, 270])
        self.assertEqual([w["slack_minutes"] for w in metrics.daily_windows], [60, 300, 210])
        self.assertEqual(metrics.minimum_daily_slack_minutes, 60)

    def test_untrimmed_legacy_summary_preserves_default_day_window(self):
        itinerary = SimpleNamespace(trip_days=1, planning_anchor_source=None, days=[day(1, DayAvailabilitySummary(), 60)])
        metrics = _metrics(itinerary, TravelIntent(destination="上海", trip_days=1))
        self.assertEqual(metrics.daily_windows[0]["available_window_minutes"], 660)
        self.assertEqual(metrics.free_buffer_minutes, 600)

    def test_remaining_blocks_exclude_gaps_and_count_overlaps_once(self):
        summary = DayAvailabilitySummary(was_trimmed=True, effective_start=time(10), effective_end=time(17),
            remaining_blocks=[
                RemainingBlockWindow(block_type="morning", start_time=time(10), end_time=time(12)),
                RemainingBlockWindow(block_type="afternoon", start_time=time(14), end_time=time(16)),
                RemainingBlockWindow(block_type="afternoon", start_time=time(15), end_time=time(17)),
            ])
        itinerary = SimpleNamespace(trip_days=1, planning_anchor_source=None, days=[day(1, summary, 60)])
        metrics = _metrics(itinerary, TravelIntent(destination="上海", trip_days=1))
        self.assertEqual(metrics.daily_windows[0]["available_window_minutes"], 300)
        self.assertEqual(metrics.free_buffer_minutes, 240)
