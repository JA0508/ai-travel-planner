from __future__ import annotations

import tempfile
import unittest
from sqlite3 import connect
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services.trip_compiler import build_itinerary_request, compile_travel_intent
from app.trips.dependencies import get_trip_repository, reset_trip_repository_cache_for_tests
from tests.test_trip_persistence_api import simple_itinerary


HANGZHOU_TEXT = """周末去杭州玩两天，想去西湖和灵隐寺。
朋友推荐龙井村，但不是必须。
周六下午两点预约了中国茶叶博物馆。
不想太赶，想吃本地小吃。
周日晚上六点前要到杭州东站。"""


class TripCompilerContractTests(unittest.TestCase):
    def test_arrival_is_not_misread_as_departure(self):
        from app.services.trip_compiler import _departure_time
        self.assertEqual(_departure_time("第三天16:30前离开"), "16:30")
        self.assertEqual(_departure_time("第三天16:30要离开"), "16:30")
        self.assertIsNone(_departure_time("第一天20:30到江北机场"))
        self.assertEqual(_departure_time("第一天20:30到江北机场，第三天16:30离开且14:30前到机场"), "16:30")
        self.assertEqual(_departure_time("第一天09:30到杭州东站，第二天18:00杭州东站离开，17:00前到站"), "18:00")
        self.assertEqual(_departure_time("上午九点到杭州东站晚上六点离开"), "18:00")
        self.assertIsNone(_departure_time("第一天20:30到机场后不再离开机场"))
        self.assertEqual(_departure_time("第三天16:30从江北机场T3离开"), "16:30")

    def test_xian_planning_instructions_do_not_create_places(self):
        text = (
            "西安两天，第一天12:00到西安北站，第二天15:00从西安北站离开，14:00前到站。"
            "一定想去兵马俑、陕西历史博物馆、大雁塔、西安城墙。每天10点开始，"
            "下午需要休息1小时，单段步行尽量25分钟以内。若安排不下，请说明冲突并让我选择，"
            "不要擅自删除必去地点，也不要牺牲返程缓冲。"
        )
        intent = compile_travel_intent(text).intent
        self.assertEqual([place.name for place in intent.must_visit_places],
                         ["兵马俑", "陕西历史博物馆", "大雁塔", "西安城墙"])
        self.assertTrue(all(place.source_fragment_ids for place in intent.must_visit_places))
        self.assertTrue(any("不要擅自删除必去地点" in fragment.text for fragment in intent.source_fragments))

    def test_negated_or_conditional_visit_words_are_not_positive_commands(self):
        from app.services.trip_compiler import _explicit_places
        for clause in ("不要擅自删除必去地点", "不是必去灵隐寺", "不想去灵隐寺",
                       "如果想去灵隐寺，请先让我确认", "若必去灵隐寺，需要再商量"):
            with self.subTest(clause=clause):
                self.assertEqual(_explicit_places(clause), ([], []))
        self.assertEqual(_explicit_places("杭州两天，我想去西湖。一定想去灵隐寺。必去龙井村。"),
                         (["西湖", "灵隐寺", "龙井村"], []))

    def test_hangzhou_fixed_activity_reaches_draft_with_exact_interval(self):
        from app.trips.intent_contracts import CompileTripIntentRequest, IntentProposalParseResult, compile_source_linked_intent

        text = (
            "两人杭州两天，第一天09:30到杭州东站，住西湖附近；第二天18:00杭州东站"
            "离开，17:00前到站。第一天14:00–16:00中国茶叶博物馆双峰馆区固定活动不可动。"
            "想去西湖、龙井村，午饭和下午需要坐下休息。"
        )
        envelope = compile_source_linked_intent(
            trip_id="fixed-activity-fixture", base_revision_id=None, parent_intent_revision_id=None,
            next_revision_number=1, created_at="2026-10-18T00:00:00Z",
            request=CompileTripIntentRequest(base_intent_revision_id=None, direct_user_text=text),
            parser_result=IntentProposalParseResult(status="success", proposal=None, parser_name="test", parser_version="test"),
            existing_trip_snapshot={}, candidates=[], candidate_workflow_states={}, candidate_preferences={},
            place_identities=[], require_fixed_place_identity=True,
        )
        events = [field.value for field in envelope.fields if field.field_path == "time.fixed_events"]
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.name, "中国茶叶博物馆双峰馆区")
        self.assertEqual((event.fixed_day, event.fixed_time_start, event.fixed_time_end), (1, "14:00", "16:00"))
        self.assertEqual(event.flexibility, "fixed")
        self.assertTrue(any(
            question.reason_code == "fixed_place_identity_not_verified" and question.blocking
            for question in envelope.clarification_queue
        ))

    def test_hangzhou_rest_preference_does_not_become_a_place(self):
        text = ("两人杭州两天，第一天09:30到杭州东站，住西湖附近；第二天18:00杭州东站离开，17:00前到站。"
                "第一天14:00–16:00中国茶叶博物馆双峰馆区固定活动不可动。"
                "想去西湖、龙井村，午饭和下午需要坐下休息。")
        intent = compile_travel_intent(text).intent
        self.assertEqual([p.name for p in intent.must_visit_places], ["西湖", "龙井村"])
        self.assertTrue(any("午饭和下午需要坐下休息" in p.value for p in intent.preferences))
        from app.trips.intent_contracts import CompileTripIntentRequest, IntentProposalParseResult, compile_source_linked_intent
        envelope = compile_source_linked_intent(
            trip_id="rest-fixture", base_revision_id=None, parent_intent_revision_id=None,
            next_revision_number=1, created_at="2026-10-17T00:00:00Z",
            request=CompileTripIntentRequest(base_intent_revision_id=None, direct_user_text=text),
            parser_result=IntentProposalParseResult(status="success", proposal=None, parser_name="test", parser_version="test"),
            existing_trip_snapshot={}, candidates=[], candidate_workflow_states={}, candidate_preferences={},
            place_identities=[],
        )
        preferences = [field for field in envelope.fields if field.field_path == "preferences.general"]
        self.assertTrue(any(field.value.preference == "午饭和下午需要坐下休息" and field.status.value == "selected" for field in preferences))

    def test_named_restaurant_is_not_removed_with_rest_preference(self):
        intent = compile_travel_intent("杭州两天，想去西湖、休息一下咖啡馆、外婆家餐厅，下午需要坐下休息。").intent
        self.assertEqual([p.name for p in intent.must_visit_places], ["西湖", "休息一下咖啡馆", "外婆家餐厅"])
        self.assertTrue(any("下午需要坐下休息" in p.value for p in intent.preferences))

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "trip-compiler.sqlite3"
        self.env = patch.dict(
            "os.environ",
            {
                "TRIP_STORE_MODE": "sqlite",
                "TRIP_STORE_PATH": str(self.database_path),
                "TRIP_ALLOWED_ORIGINS": "http://testserver",
                "CORS_ALLOW_ORIGINS": "http://testserver",
            },
        )
        self.env.start()
        reset_trip_repository_cache_for_tests()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        reset_trip_repository_cache_for_tests()
        self.env.stop()
        self.temp_dir.cleanup()

    def trip_count(self) -> int:
        get_trip_repository()
        with connect(self.database_path) as connection:
            return int(connection.execute("SELECT COUNT(*) FROM trips").fetchone()[0])

    def test_hangzhou_text_compiles_to_typed_intent_and_scheduler_input(self) -> None:
        compiled = compile_travel_intent(HANGZHOU_TEXT)
        intent = compiled.intent

        self.assertEqual(compiled.status, "ready")
        self.assertEqual(intent.contract_version, "1")
        self.assertEqual(intent.destination, "杭州")
        self.assertEqual(intent.trip_days, 2)
        self.assertEqual(intent.pace, "relaxed")
        self.assertEqual([place.name for place in intent.must_visit_places], ["西湖", "灵隐寺"])
        self.assertEqual([place.name for place in intent.optional_places], ["龙井村"])
        self.assertEqual([(event.name, event.day, event.start_time, event.end_time) for event in intent.fixed_events], [("中国茶叶博物馆", 1, "14:00", "16:00")])
        self.assertIn("本地小吃", [item.value for item in intent.preferences])
        self.assertTrue(all(item.source_fragment_ids for item in [*intent.must_visit_places, *intent.optional_places, *intent.fixed_events]))

        request = build_itinerary_request(intent)
        self.assertEqual(request.city, "杭州")
        self.assertEqual(request.trip_days, 2)
        self.assertTrue(request.auto_fill_sparse_days)
        self.assertEqual([item.name for item in request.scenic_spots], ["西湖", "灵隐寺", "龙井村", "中国茶叶博物馆"])
        self.assertEqual(request.scenic_spots[-1].fixed_day, 1)
        self.assertEqual(request.scenic_spots[-1].resolved_duration_minutes, 120)
        self.assertEqual([item.intent_ownership for item in request.scenic_spots[:3]], ["user_must", "user_must", "user_optional"])

    def test_missing_information_stays_in_confirmation_queue(self) -> None:
        compiled = compile_travel_intent("周末想去苏州，想看看园林，别太累。")

        self.assertEqual(compiled.status, "needs_confirmation")
        self.assertEqual(compiled.intent.destination, "苏州")
        self.assertIsNone(compiled.intent.trip_days)
        self.assertIn("trip_days", [item.field for item in compiled.intent.unresolved_items])
        self.assertIn("date_window", [item.field for item in compiled.intent.unresolved_items])

    def test_arrival_after_fixed_event_is_a_hard_conflict(self) -> None:
        compiled = compile_travel_intent("下午三点到上海，下午两点到四点预约了上海博物馆。")

        self.assertEqual(compiled.status, "hard_conflict")
        self.assertIn("到达时间晚于固定安排", compiled.conflicts[0])

    def test_four_day_language_stays_in_confirmation_instead_of_raising_a_server_error(self) -> None:
        response = self.client.post(
            "/trip-compiler/intents/compile",
            json={"text": "去杭州玩四天，想去西湖和灵隐寺，节奏轻松一些。"},
        )

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["status"], "needs_confirmation")
        self.assertIsNone(body["intent"]["trip_days"])
        self.assertIn("unresolved_trip_days_v1_limit", [item["stable_id"] for item in body["intent"]["unresolved_items"]])

    def test_blocked_intent_returns_422_without_creating_a_trip(self) -> None:
        compiled = compile_travel_intent("周末想去苏州，想看看园林，别太累。")
        before = self.trip_count()
        response = self.client.post(
            "/trip-compiler/trips",
            json={"intent": compiled.intent.model_dump(mode="json")},
            headers={"Origin": "http://testserver", "X-Idempotency-Key": "compiler-blocked"},
        )

        self.assertEqual(response.status_code, 422, response.text)
        self.assertIn("destination and trip_days are required", response.json()["detail"])
        self.assertEqual(self.trip_count(), before)

    def test_out_of_range_or_inconsistent_plan_payloads_are_rejected_before_persistence(self) -> None:
        intent_payload = compile_travel_intent(HANGZHOU_TEXT).intent.model_dump(mode="json")
        invalid_payloads = []

        too_long = {**intent_payload, "trip_days": 4}
        invalid_payloads.append(too_long)

        fixed_day_outside_trip = {**intent_payload, "fixed_events": [{**intent_payload["fixed_events"][0], "day": 3}]}
        invalid_payloads.append(fixed_day_outside_trip)

        for index, payload in enumerate(invalid_payloads):
            with self.subTest(payload=index), patch("app.api.routes.trip_compiler.get_trip_persistence_service") as persistence:
                response = self.client.post(
                    "/trip-compiler/trips",
                    json={"intent": payload},
                    headers={"Origin": "http://testserver", "X-Idempotency-Key": f"compiler-invalid-{index}"},
                )

            self.assertEqual(response.status_code, 422, response.text)
            persistence.assert_not_called()

    def test_confirmed_compiler_intent_creates_revision_one(self) -> None:
        compiled = compile_travel_intent(HANGZHOU_TEXT)
        with patch("app.trips.service.build_itinerary_response", return_value=simple_itinerary(2)):
            response = self.client.post(
                "/trip-compiler/trips",
                json={"intent": compiled.intent.model_dump(mode="json")},
                headers={"Origin": "http://testserver", "X-Idempotency-Key": "compiler-hangzhou"},
            )

        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["current_revision"]["revision_number"], 1)
        self.assertIn("HttpOnly", response.headers["set-cookie"])


if __name__ == "__main__":
    unittest.main()
