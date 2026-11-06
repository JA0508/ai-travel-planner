from types import SimpleNamespace
import pytest
from app.services.verified_transfer import validate_departure_transfer
from app.schemas.itinerary import VerifiedPlaceRef, VerifiedTravelBoundary


def test_arrive_by_cannot_be_later_than_departure():
    with pytest.raises(ValueError, match="arrive_by"):
        VerifiedTravelBoundary(day=3, local_time="14:00", arrive_by_time="14:30", place=VerifiedPlaceRef(stable_id="departure", original_name="机场", canonical_name="江北机场", provider="amap", provider_place_id="airport", latitude=29.7, longitude=106.6))


def test_late_and_unknown_transfer_rejected():
    boundary = VerifiedTravelBoundary(day=3, local_time="16:30", arrive_by_time="14:30", place=VerifiedPlaceRef(stable_id="boundary-departure", original_name="机场", canonical_name="江北机场", provider="amap", provider_place_id="airport", latitude=29.7, longitude=106.6))
    item = SimpleNamespace(end_time="14:00", latitude=29.5, longitude=106.5)
    itinerary = SimpleNamespace(days=[SimpleNamespace(day=3, blocks=[SimpleNamespace(items=[item])])])
    with pytest.raises(ValueError, match="departure_transfer_late"):
        validate_departure_transfer(itinerary, boundary, lambda **kw: {"duration_s": 1860, "source": "amap_driving"})
    with pytest.raises(ValueError, match="departure_transfer_unverified"):
        validate_departure_transfer(itinerary, boundary, lambda **kw: {"duration_s": 0, "source": "local_estimate"})
    validate_departure_transfer(itinerary, boundary, lambda **kw: {"duration_s": 1800, "source": "amap_driving"})


@pytest.mark.parametrize("source,duration", [("amap_estimate", 1), ("amap", True), ("amap", float("nan"))])
def test_transfer_rejects_invalid_provider_evidence(source, duration):
    boundary = VerifiedTravelBoundary(day=3, local_time="16:30", arrive_by_time="14:30", place=VerifiedPlaceRef(stable_id="departure", original_name="机场", canonical_name="江北机场", provider="amap", provider_place_id="airport", latitude=29.7, longitude=106.6))
    itinerary = SimpleNamespace(days=[SimpleNamespace(day=3, blocks=[SimpleNamespace(items=[SimpleNamespace(end_time="14:00", latitude=29.5, longitude=106.5)])])])
    with pytest.raises(ValueError, match="departure_transfer_unverified"):
        validate_departure_transfer(itinerary, boundary, lambda **kw: {"source": source, "duration_s": duration})


def test_regeneration_preserves_verified_transfer():
    from app.schemas.itinerary import RegenerationIntentSummary
    from app.api.routes.itinerary import build_itinerary_request_from_regeneration_intent
    boundary = VerifiedTravelBoundary(day=3, local_time="16:30", arrive_by_time="14:30", place=VerifiedPlaceRef(stable_id="departure", original_name="机场", canonical_name="江北机场", provider="amap", provider_place_id="airport", latitude=29.7, longitude=106.6))
    intent = RegenerationIntentSummary(city="重庆", suggested_trip_days=3, trip_days_basis="explicit", departure_transfer=boundary)
    restored = RegenerationIntentSummary.model_validate_json(intent.model_dump_json())
    request = build_itinerary_request_from_regeneration_intent(restored, auto_fill_sparse_days=False)
    assert request.departure_transfer == boundary
    from app.api.routes.itinerary import build_replan_request
    from app.schemas.intent import ParsedTripIntentResponse
    followup = ParsedTripIntentResponse(city="重庆", scenic_spots=[], restaurants=[], preferences=[])
    replanned, _, _ = build_replan_request(base_intent=restored, follow_up_text="轻松一点", follow_up_intent=followup, auto_fill_sparse_days=False)
    assert replanned.departure_transfer == boundary


def test_generation_save_roundtrip_and_changed_endpoint_guard(monkeypatch):
    from app.api.routes import itinerary as api
    from app.schemas.itinerary import ItineraryRequest, ItineraryResponse
    from app.services.verified_transfer import stored_transfer_checks_valid
    from fastapi import HTTPException
    boundary = VerifiedTravelBoundary(day=1, local_time="23:59", arrive_by_time="23:00", place=VerifiedPlaceRef(stable_id="departure", original_name="机场", canonical_name="江北机场", provider="amap", provider_place_id="airport", latitude=29.7, longitude=106.6))
    request = ItineraryRequest(city="重庆", scenic_spots=[{"name": "洪崖洞", "resolved_latitude": 29.56, "resolved_longitude": 106.57, "fixed_day": 1, "fixed_time_start": "10:00", "fixed_time_end": "11:00"}], restaurants=[], trip_days=1, auto_fill_sparse_days=False, departure_transfer=boundary)
    calls = []
    def route(**kwargs):
        calls.append(kwargs)
        return {"source": "amap_driving", "duration_s": 1800}
    monkeypatch.setattr(api, "get_route", route)
    result = api.build_itinerary_response(request)
    restored = ItineraryResponse.model_validate_json(result.model_dump_json())
    assert restored.transfer_checks[0].boundary == boundary
    assert stored_transfer_checks_valid(restored)
    assert calls[-1]["dest_lat"] == boundary.place.latitude
    assert calls[-1]["mode"] == "drive"
    item = max((item for day in restored.days for block in day.blocks for item in block.items), key=lambda item: item.end_time)
    item.latitude += .01
    assert not stored_transfer_checks_valid(restored)
    monkeypatch.setattr(api, "get_route", lambda **kw: {"source": "amap_driving", "duration_s": 86400})
    with pytest.raises(HTTPException) as error:
        api.build_itinerary_response(request)
    assert error.value.detail["code"] == "departure_transfer_late"


def test_arrival_requires_transfer_time_and_uses_airport_as_origin():
    from app.services.verified_transfer import validate_transfer
    boundary = VerifiedTravelBoundary(day=1, local_time="20:30", place=VerifiedPlaceRef(stable_id="arrival", original_name="机场", canonical_name="江北机场", provider="amap", provider_place_id="airport", latitude=29.7, longitude=106.6))
    itinerary = SimpleNamespace(days=[SimpleNamespace(day=1, blocks=[SimpleNamespace(items=[SimpleNamespace(start_time="21:00", latitude=29.5, longitude=106.5)])])])
    def route(**kwargs):
        assert kwargs["origin_lat"] == 29.7
        return {"source": "amap_driving", "duration_s": 1801}
    with pytest.raises(ValueError, match="arrival_transfer_late"):
        validate_transfer(itinerary, boundary, "arrival", route)
