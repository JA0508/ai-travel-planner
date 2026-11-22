from types import SimpleNamespace
import pytest
from app.trips.draft_intent_edits import DraftIntentEditRequest
from app.trips.intent_contracts import PlaceIdentity
from app.services.draft_intent_projection import _boundary_transfer, DraftIntentProjectionError
from app.schemas.itinerary import VerifiedTravelBoundary


def test_endpoint_edit_persists_pending_identity_and_clock():
    from tests.test_draft_intent_editing import DraftIntentEditingApiTests
    from unittest.mock import patch
    fixture = DraftIntentEditingApiTests()
    fixture.setUp()
    try:
        client = fixture.client
        headers = {"Origin": "http://testserver", "X-Idempotency-Key": "endpoint-create"}
        created = client.post("/trips/drafts", json={"direct_user_text": "重庆三天，Day1 20:30到江北机场。"}, headers=headers)
        trip = created.json()["trip"]["id"]
        compiled = client.post(f"/trips/{trip}/preplan-intent/compile", json={"base_intent_revision_id": None, "structured_overrides": {"city": "重庆", "trip_days": 3}}, headers={**headers, "X-Idempotency-Key": "endpoint-compile"})
        assert compiled.status_code == 201, compiled.text
        version = client.get(f"/trips/{trip}/draft").json()["trip"]["draft_version"]
        identity = PlaceIdentity(stable_id="arrival_endpoint", original_name="酒店", ownership="fixed", resolution_status="unresolved")
        payload = dict(base_intent_revision_id=compiled.json()["revision"]["id"], base_draft_version=version, operations=[dict(operation="set_transfer_endpoint", role="arrival", query="酒店", local_time="21:30")])
        with patch("app.trips.service.discover_fixed_event_identity", return_value=identity):
            result = client.post(f"/trips/{trip}/preplan-intent/edits", json=payload, headers={**headers, "X-Idempotency-Key": "endpoint-edit"})
        assert result.status_code == 201, result.text
        saved = client.get(f"/trips/{trip}/preplan-intent").json()
        endpoint = next(i for i in saved["envelope"]["formal_contract"]["place_identities"] if i["ownership"] == "arrival_endpoint")
        assert endpoint["transfer_endpoint_time"] == "21:30:00"
        assert endpoint["resolution_status"] != "verified"
    finally:
        fixture.tearDown()


def test_endpoint_operation_rejects_client_geometry():
    with pytest.raises(ValueError):
        DraftIntentEditRequest.model_validate(dict(base_intent_revision_id="draft", base_draft_version=1, operations=[dict(operation="set_transfer_endpoint", role="arrival", query="酒店", local_time="21:30", latitude=29)]))


def test_confirmed_endpoint_clock_survives_identity_roundtrip_and_projection():
    airport = PlaceIdentity(stable_id="arrival", original_name="机场", canonical_name="机场", ownership="arrival", resolution_status="verified", provider="amap", provider_place_id="airport", latitude=29.7, longitude=106.6)
    hotel = airport.model_copy(update={"stable_id": "arrival_endpoint", "ownership": "arrival_endpoint", "transfer_endpoint_time": "21:30", "provider_place_id": "hotel"})
    hotel = PlaceIdentity.model_validate_json(hotel.model_dump_json())
    formal = SimpleNamespace(arrival_boundary=SimpleNamespace(day=1, local_time=__import__('datetime').time(20,30), local_datetime=None, arrive_by_time=None), place_identities=[airport, hotel])
    result = _boundary_transfer(formal, "arrival")
    assert VerifiedTravelBoundary.model_validate_json(result.model_dump_json()).transfer_endpoint.local_time.hour == 21
    formal.place_identities = [airport, hotel.model_copy(update={"resolution_status": "ambiguous"})]
    with pytest.raises(DraftIntentProjectionError, match="确认"):
        _boundary_transfer(formal, "arrival")
