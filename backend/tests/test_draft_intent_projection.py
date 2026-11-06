from __future__ import annotations

import unittest
from datetime import datetime

from app.services.draft_intent_projection import DraftIntentProjectionError, project_confirmed_draft_intent
from app.trips.intent_contracts import (
    CompileTripIntentRequest,
    IntentProposalParseResult,
    IntentFixedEventValue,
    IntentStructuredOverrides,
    PlaceIdentity,
    PlaceResolutionOption,
    compile_source_linked_intent,
)


def verified_boundary_identities(city):
    name = "虹桥站" if city == "上海" else "江北机场"
    return [PlaceIdentity(
        stable_id=f"fixture-{role}", original_name=name, canonical_name=name,
        city=city, ownership=role, resolution_status="verified", provider="amap",
        provider_place_id=f"fixture-{city}-terminal", latitude=29.72, longitude=106.64,
        source_fragment_ids=["fixture"],
    ) for role in ("arrival", "departure")]


def window_only_request(projected):
    from app.services.trip_compiler import build_itinerary_request
    # CQ-A characterizes availability intersections independently of CQ-B route evidence.
    request = build_itinerary_request(projected)
    assert request.arrival_transfer is not None
    assert request.departure_transfer is not None
    return request.model_copy(update={"arrival_transfer": None, "departure_transfer": None})


class DraftIntentProjectionTests(unittest.TestCase):
    def test_real_city_start_requests_survive_roundtrip_and_scheduler(self):
        from datetime import time
        from app.api.routes.itinerary import build_itinerary_response
        from app.services.trip_compiler import build_itinerary_request
        from app.trips.intent_contracts import SourceLinkedTripIntentEnvelope
        cases = [
            ("上海", "上海两天，第一天21:30到虹桥站，住南京东路附近，第二天13:00虹桥站离开，12:00前到站。想看外滩，第二天10点开始，想吃小笼。不得把两天当作两个全天；如无法安排应解释取舍，不牺牲返程缓冲。", {1: time(21, 30), 2: time(10)}, 2, time(12)),
            ("重庆", "重庆三日，两位朋友。Day1 20:30到江北机场，住解放碑附近，Day3 16:30离开且14:30前到机场；想去洪崖洞、解放碑、李子坝轻轨站、鹅岭二厂、山城步道、南山一棵树；喜欢火锅、小面、小吃；每天10点开始、单段步行尽量25分钟以内、下午坐下休息。", {1: time(20, 30), 2: time(10), 3: time(10)}, 3, time(14, 30)),
        ]
        for city, text, starts, last_day, end in cases:
            with self.subTest(city=city):
                envelope = compile_source_linked_intent(
                    trip_id="start-boundary", base_revision_id=None, parent_intent_revision_id=None,
                    next_revision_number=1, created_at="2026-10-16T00:00:00Z",
                    request=CompileTripIntentRequest(base_intent_revision_id=None, direct_user_text=text),
                    parser_result=IntentProposalParseResult(status="success", proposal=None, parser_name="test", parser_version="test"),
                    existing_trip_snapshot={}, candidates=[], candidate_workflow_states={}, candidate_preferences={},
                    place_identities=[PlaceIdentity(stable_id="fixture", original_name="景点", canonical_name="景点", city=city, ownership="must", resolution_status="verified", provider="amap", provider_place_id="fixture", latitude=31.24, longitude=121.49, source_fragment_ids=["fixture"]), *verified_boundary_identities(city)],
                )
                restored = SourceLinkedTripIntentEnvelope.model_validate_json(envelope.model_dump_json())
                request = window_only_request(project_confirmed_draft_intent(restored))
                from app.core.scheduler import select_explicit_day_windows
                bounds = select_explicit_day_windows(request.availability_windows, last_day)
                self.assertEqual({day: bound[0] for day, bound in bounds.items()}, starts)
                self.assertEqual(bounds[last_day][1], end)
                itinerary = build_itinerary_response(request)
                self.assertTrue(any(block.items for day in itinerary.days for block in day.blocks))
                if city == "上海":
                    from app.services.constraint_planning import _metrics
                    metrics = _metrics(itinerary, project_confirmed_draft_intent(restored))
                    self.assertEqual([window["available_window_minutes"] for window in metrics.daily_windows], [0, 120])
                    self.assertEqual(metrics.minimum_daily_slack_minutes, 0)
                for day in itinerary.days:
                    if day.availability_summary.effective_start is None:
                        self.assertEqual([item for block in day.blocks for item in block.items], [])
                    else:
                        self.assertGreaterEqual(day.availability_summary.effective_start, starts[day.day])
                    if day.day == last_day:
                        self.assertLessEqual(day.availability_summary.effective_end, end)
                    for block in day.blocks:
                        for item in block.items:
                            self.assertGreaterEqual(item.start_time, starts[day.day])
                            if day.day == last_day:
                                self.assertLessEqual(item.end_time, end)

    def test_all_day_availability_constraints_intersect_including_boundary_days(self):
        from app.core.scheduler import select_explicit_day_windows
        from app.schemas import AvailabilityWindow
        from datetime import time
        windows = [AvailabilityWindow(day=1, available_end="14:00"), AvailabilityWindow(day=2, available_start="12:00"), AvailabilityWindow(day=2, available_end="18:00"), AvailabilityWindow(day=3, available_start="13:00")]
        self.assertEqual(select_explicit_day_windows(windows, 3), {1: (None, time(14)), 2: (time(12), time(18)), 3: (time(13), None)})

    def test_relative_boundaries_survive_canonical_roundtrip_and_reach_scheduler(self):
        from app.services.trip_compiler import build_itinerary_request
        from app.trips.intent_contracts import SourceLinkedTripIntentEnvelope
        envelope = compile_source_linked_intent(
            trip_id="relative", base_revision_id=None, parent_intent_revision_id=None,
            next_revision_number=1, created_at="2026-10-12T00:00:00Z",
            request=CompileTripIntentRequest(base_intent_revision_id=None, direct_user_text="重庆三天。Day1 20:30到江北机场。Day3 16:30离开且14:30前到机场。"),
            parser_result=IntentProposalParseResult(status="success", proposal=None, parser_name="test", parser_version="test"),
            existing_trip_snapshot={}, candidates=[], candidate_workflow_states={}, candidate_preferences={},
            place_identities=[PlaceIdentity(stable_id="fixture-hongyadong", original_name="洪崖洞", canonical_name="洪崖洞", city="重庆", ownership="must", resolution_status="verified", provider="amap", provider_place_id="fixture-hongyadong", latitude=29.563, longitude=106.572, source_fragment_ids=["fixture"]), *verified_boundary_identities("重庆")],
        )
        restored = SourceLinkedTripIntentEnvelope.model_validate_json(envelope.model_dump_json())
        self.assertEqual(len(restored.formal_contract.availability_windows), 2)
        self.assertTrue(all(w.date is None for w in restored.formal_contract.availability_windows))
        projected = project_confirmed_draft_intent(restored)
        self.assertTrue(all(c.source_fragment_ids for c in projected.constraints))
        self.assertTrue(all(c.source_fragment_ids[0].startswith("direct_user_text:") for c in projected.constraints))
        request = window_only_request(projected)
        self.assertEqual([(w.day, w.available_start, w.available_end) for w in request.availability_windows], [(1, "20:30", None), (3, None, "14:30")])
        from app.api.routes.itinerary import build_itinerary_response
        from datetime import time
        itinerary = build_itinerary_response(request)
        for day in itinerary.days:
            for block in day.blocks:
                for item in block.items:
                    if day.day == 1:
                        self.assertGreaterEqual(item.start_time, time(20, 30))
                    if day.day == 3:
                        self.assertLessEqual(item.end_time, time(14, 30))
        self.assertTrue(itinerary.days[0].availability_summary.was_trimmed)
        from app.schemas import AvailabilityWindow
        constrained = build_itinerary_response(request.model_copy(update={"availability_windows": [AvailabilityWindow(day=2, available_start="12:00"), AvailabilityWindow(day=2, available_end="18:00")]}))
        self.assertGreaterEqual(constrained.days[1].availability_summary.effective_start, time(12))
        self.assertLessEqual(constrained.days[1].availability_summary.effective_end, time(18))
        impossible = build_itinerary_response(request.model_copy(update={"availability_windows": [AvailabilityWindow(day=2, available_start="18:00"), AvailabilityWindow(day=2, available_end="12:00")]}))
        self.assertTrue(impossible.days[1].availability_summary.was_trimmed)
        self.assertEqual([item for block in impossible.days[1].blocks for item in block.items], [])
        from app.trips.intent_contracts import AvailabilityWindowIntent
        for values in ({"day": 4, "start_time": "10:00"}, {"day": 2, "start_time": "23:00", "end_time": "02:00", "crosses_midnight": True}):
            invalid = AvailabilityWindowIntent(metadata=restored.formal_contract.availability_windows[0].metadata, timezone="Asia/Shanghai", **values)
            modified = restored.model_copy(update={"formal_contract": restored.formal_contract.model_copy(update={"availability_windows": [invalid]})})
            with self.assertRaises(DraftIntentProjectionError):
                project_confirmed_draft_intent(modified)

    def test_relative_window_validation_and_calendar_compatibility(self):
        from app.trips.intent_contracts import AvailabilityWindowInput
        from pydantic import ValidationError
        for payload in ({"day": 0, "start_time": "10:00"}, {"day": 2}, {"day": 2, "date": "2026-10-12", "end_time": "14:30"}, {"day": 2, "start_time": "23:00", "end_time": "02:00"}):
            with self.subTest(payload=payload), self.assertRaises(ValidationError):
                AvailabilityWindowInput(timezone="Asia/Shanghai", **payload)
        calendar = AvailabilityWindowInput(date="2026-10-12", start_time="10:00", end_time="16:00", timezone="Asia/Shanghai")
        self.assertIsNone(calendar.day)


    def test_unconfirmed_required_place_never_projects_to_planning_run_input(self) -> None:
        envelope = self._envelope(
            PlaceIdentity(
                stable_id="place_west_lake", original_name="西湖", city="杭州", ownership="must",
                resolution_status="ambiguous", source_fragment_ids=["direct"],
                confirmation_options=[PlaceResolutionOption(provider_place_id="amap-west-lake", canonical_name="西湖风景名胜区")],
            )
        )
        self.assertEqual(envelope.planner_ready_status.value, "needs_clarification")
        with self.assertRaises(DraftIntentProjectionError) as raised:
            project_confirmed_draft_intent(envelope)
        self.assertEqual(raised.exception.code, "draft_intent_not_planner_ready")

    def test_verified_provider_identity_is_the_only_place_projected(self) -> None:
        envelope = self._envelope(
            PlaceIdentity(
                stable_id="place_west_lake", original_name="西湖", canonical_name="西湖风景名胜区", city="杭州",
                ownership="must", resolution_status="verified", provider="amap", provider_place_id="amap-west-lake",
                latitude=30.235, longitude=120.148, source_fragment_ids=["direct"], resolution_confidence=1.0,
            )
        )
        projected = project_confirmed_draft_intent(envelope)
        self.assertEqual(projected.destination, "杭州")
        self.assertEqual(projected.trip_days, 2)
        self.assertEqual([item.name for item in projected.must_visit_places], ["西湖风景名胜区"])

    def test_four_day_draft_is_not_silently_sent_to_three_day_compiler(self) -> None:
        envelope = self._envelope(
            PlaceIdentity(
                stable_id="place_west_lake", original_name="西湖", canonical_name="西湖风景名胜区", city="杭州",
                ownership="must", resolution_status="verified", provider="amap", provider_place_id="amap-west-lake",
                latitude=30.235, longitude=120.148, source_fragment_ids=["direct"], resolution_confidence=1.0,
            ),
            trip_days=4,
        )
        with self.assertRaises(DraftIntentProjectionError) as raised:
            project_confirmed_draft_intent(envelope)
        self.assertEqual(raised.exception.code, "draft_intent_trip_days_unsupported")

    def test_confirmed_draft_fixed_event_is_projected_without_reinterpreting_its_window(self) -> None:
        envelope = self._envelope(
            PlaceIdentity(
                stable_id="place_west_lake", original_name="西湖", canonical_name="西湖风景名胜区", city="杭州",
                ownership="must", resolution_status="verified", provider="amap", provider_place_id="amap-west-lake",
                latitude=30.235, longitude=120.148, source_fragment_ids=["direct"], resolution_confidence=1.0,
            ),
            fixed_events=[IntentFixedEventValue(
                name="博物馆预约", event_id="fixed_museum", fixed_day=2,
                start_at=datetime(2026, 10, 2, 14, 0), end_at=datetime(2026, 10, 2, 16, 0),
                timezone="Asia/Shanghai",
            )],
            extra_identities=[PlaceIdentity(
                stable_id="fixed_museum", original_name="中国茶叶博物馆", canonical_name="中国茶叶博物馆（双峰馆区）", city="杭州",
                ownership="fixed", fixed_event_id="fixed_museum", resolution_status="verified", provider="amap", provider_place_id="amap-tea-museum",
                latitude=30.218, longitude=120.104, source_fragment_ids=["direct"], resolution_confidence=1.0,
            )],
        )
        projected = project_confirmed_draft_intent(envelope)
        self.assertEqual([(item.name, item.day, item.start_time, item.end_time) for item in projected.fixed_events], [
            ("中国茶叶博物馆（双峰馆区）", 2, "14:00", "16:00"),
        ])
        self.assertEqual(projected.fixed_events[0].verified_place.provider_place_id, "amap-tea-museum")

    def test_fixed_event_without_verified_identity_never_projects(self) -> None:
        envelope = self._envelope(
            PlaceIdentity(
                stable_id="place_west_lake", original_name="西湖", canonical_name="西湖风景名胜区", city="杭州",
                ownership="must", resolution_status="verified", provider="amap", provider_place_id="amap-west-lake",
                latitude=30.235, longitude=120.148, source_fragment_ids=["direct"], resolution_confidence=1.0,
            ),
            fixed_events=[IntentFixedEventValue(
                name="博物馆预约", event_id="fixed_museum", fixed_day=2,
                start_at=datetime(2026, 10, 2, 14, 0), end_at=datetime(2026, 10, 2, 16, 0),
                timezone="Asia/Shanghai",
            )],
        )
        with self.assertRaises(DraftIntentProjectionError) as raised:
            project_confirmed_draft_intent(envelope)
        self.assertEqual(raised.exception.code, "draft_intent_fixed_event_identity_unconfirmed")

    def test_direct_language_fixed_event_links_to_its_single_discovered_identity(self) -> None:
        fixed_identity = PlaceIdentity(
            stable_id="fixed_tea_museum",
            fixed_event_id="fixed_tea_museum",
            original_name="中国茶叶博物馆",
            canonical_name="中国茶叶博物馆（双峰馆区）",
            city="杭州",
            ownership="fixed",
            resolution_status="verified",
            provider="amap",
            provider_place_id="amap-tea-museum",
            latitude=30.218,
            longitude=120.104,
            source_fragment_ids=["direct"],
            resolution_confidence=1.0,
        )
        envelope = compile_source_linked_intent(
            trip_id="trip_projection",
            base_revision_id=None,
            parent_intent_revision_id=None,
            next_revision_number=1,
            created_at="2026-08-04T00:00:00Z",
            request=CompileTripIntentRequest(
                base_intent_revision_id=None,
                direct_user_text="去杭州玩两天，第二天下午两点到四点预约了中国茶叶博物馆。",
            ),
            parser_result=IntentProposalParseResult(
                status="success", proposal=None, parser_name="test", parser_version="test",
            ),
            existing_trip_snapshot={},
            candidates=[],
            candidate_workflow_states={},
            candidate_preferences={},
            place_identities=[fixed_identity],
        )

        event = envelope.formal_contract.fixed_events[0]
        self.assertEqual(event.event_id, "fixed_tea_museum")
        self.assertEqual(
            (event.fixed_day, event.fixed_time_start, event.fixed_time_end),
            (2, "14:00", "16:00"),
        )
        projected = project_confirmed_draft_intent(envelope)
        self.assertEqual(projected.fixed_events[0].verified_place.provider_place_id, "amap-tea-museum")
        self.assertEqual(
            (projected.fixed_events[0].start_time, projected.fixed_events[0].end_time),
            ("14:00", "16:00"),
        )

    def _envelope(self, identity: PlaceIdentity, *, trip_days: int = 2, fixed_events: list[IntentFixedEventValue] | None = None, extra_identities: list[PlaceIdentity] | None = None):
        return compile_source_linked_intent(
            trip_id="trip_projection",
            base_revision_id=None,
            parent_intent_revision_id=None,
            next_revision_number=1,
            created_at="2026-08-04T00:00:00Z",
            request=CompileTripIntentRequest(
                base_intent_revision_id=None,
                structured_overrides=IntentStructuredOverrides(
                    city="杭州", trip_days=trip_days, pace="relaxed", fixed_events=fixed_events or [],
                ),
            ),
            parser_result=IntentProposalParseResult(
                status="success", proposal=None, parser_name="test", parser_version="test",
            ),
            existing_trip_snapshot={},
            candidates=[],
            candidate_workflow_states={},
            candidate_preferences={},
            place_identities=[identity, *(extra_identities or [])],
        )
