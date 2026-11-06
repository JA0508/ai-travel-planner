from datetime import time

import pytest
from pydantic import ValidationError

from app.trips.intent_contracts import TravelBoundaryInput


def test_relative_boundary_roundtrip_without_inventing_date():
    boundary = TravelBoundaryInput(day=3, local_time="16:30", arrive_by_time="14:30", timezone="Asia/Shanghai", location_text="机场")
    restored = TravelBoundaryInput.model_validate_json(boundary.model_dump_json())
    assert restored.local_datetime is None
    assert restored.day == 3
    assert restored.local_time == time(16, 30)
    assert restored.arrive_by_time == time(14, 30)
    assert restored.location_candidate_id is None


@pytest.mark.parametrize("extra", [{}, {"day": 3}, {"local_time": "16:30"}, {"day": 3, "local_time": "16:30", "local_datetime": "2026-11-04T16:30:00"}])
def test_boundary_requires_one_complete_time_representation(extra):
    with pytest.raises(ValidationError):
        TravelBoundaryInput(timezone="Asia/Shanghai", **extra)


def test_chongqing_boundaries_survive_formal_contract_roundtrip():
    from app.trips.intent_contracts import CompileTripIntentRequest, IntentProposalParseResult, SourceLinkedTripIntentEnvelope, compile_source_linked_intent
    text = "两位朋友重庆三日，Day1 20:30到江北机场、住解放碑附近，Day3 16:30离开且14:30前到机场；洪崖洞、解放碑、李子坝轻轨站、鹅岭二厂、山城步道、南山一棵树；火锅小面小吃；10点开始、单段步行尽量25分钟以内、下午坐下休息。"
    envelope = compile_source_linked_intent(
        trip_id="cq-relative-fixture", base_revision_id=None, parent_intent_revision_id=None,
        next_revision_number=1, created_at="2026-11-04T00:00:00Z",
        request=CompileTripIntentRequest(base_intent_revision_id=None, direct_user_text=text),
        parser_result=IntentProposalParseResult(status="success", proposal=None, parser_name="test", parser_version="test"),
        existing_trip_snapshot={}, candidates=[], candidate_workflow_states={}, candidate_preferences={}, place_identities=[], require_fixed_place_identity=True,
    )
    contract = SourceLinkedTripIntentEnvelope.model_validate_json(envelope.model_dump_json()).formal_contract
    assert contract.arrival_boundary.day == 1
    assert contract.arrival_boundary.local_time == time(20, 30)
    assert contract.departure_boundary.day == 3
    assert contract.departure_boundary.local_time == time(16, 30)
    assert contract.departure_boundary.arrive_by_time == time(14, 30)
    assert contract.departure_boundary.local_datetime is None
    assert contract.departure_boundary.location_candidate_id is None


def test_arrive_by_cannot_be_after_boundary_clock():
    with pytest.raises(ValidationError):
        TravelBoundaryInput(day=3, local_time="16:30", arrive_by_time="18:30", timezone="Asia/Shanghai")


@pytest.mark.parametrize("text", ["第一天10:00到洪崖洞", "Day1 120:30到江北机场", "Day3 116:30离开", "Day0 12:00到江北机场", "Day61 12:00到江北机场"])
def test_invalid_or_non_transport_text_does_not_create_boundary(text):
    from app.services.relative_travel_boundaries import extract_relative_travel_boundaries
    assert extract_relative_travel_boundaries(text) == {}


def test_conflicting_text_cutoff_returns_explicit_recoverable_error():
    from app.trips.intent_contracts import _fields_from_user_text
    from app.trips.errors import TripError
    with pytest.raises(TripError) as caught:
        _fields_from_user_text("重庆三天，Day3 16:30离开且18:30前到机场")
    assert caught.value.code == "travel_boundary_time_conflict"
    assert caught.value.to_error_payload()["error"]["recoverable"] is True

@pytest.mark.parametrize("text,expected", [
    ("第一天09:30到杭州东站18:00离开", "18:00"),
    ("第一天20:30到江北机场后不再离开", None),
    ("第三天12:16:30离开", None),
])
def test_departure_cannot_cross_clock_or_negation(text, expected):
    from app.services.relative_travel_boundaries import extract_relative_travel_boundaries
    assert extract_relative_travel_boundaries(text).get("departure_boundary", {}).get("local_time") == expected
