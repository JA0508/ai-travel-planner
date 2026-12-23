from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.trips.dependencies import reset_trip_repository_cache_for_tests
from app.schemas.itinerary import FollowUpInterpretationSummary, PlanningAssumptionSummary
from tests.test_trip_mutation_commands import command_itinerary
from tests.test_trip_persistence_api import create_command_trip, simple_trip_intent, stop_id_by_name


def private_itinerary():
    follow_up = FollowUpInterpretationSummary(raw_text="PRIVATE-follow-up")
    intent = simple_trip_intent(1).model_copy(update={
        "raw_text": "PRIVATE-source", "latest_follow_up_text": "PRIVATE-latest",
        "follow_up_interpretation": follow_up,
    })
    assumptions = PlanningAssumptionSummary(
        trip_days_basis="explicit", user_seed_scenic_count=3, user_seed_restaurant_count=0,
        fixed_event_count=0, availability_window_count=0, auto_seeded_poi_count=0,
        auto_seeded_meal_count=0, auto_filled_count=0, follow_up_interpretation=follow_up,
    )
    return command_itinerary().model_copy(update={"trip_intent": intent, "planning_assumptions": assumptions})


def shared_response(response):
    assert response.status_code == 200
    assert "PRIVATE-" not in response.text
    return response.json()


@pytest.fixture(params=["sqlite", "memory"])
def saved(request, tmp_path, monkeypatch):
    monkeypatch.setenv("TRIP_STORE_MODE", request.param)
    monkeypatch.setenv("TRIP_ALLOWED_ORIGINS", "http://testserver")
    monkeypatch.setenv("TRIP_STORE_PATH", str(tmp_path / "trips.db"))
    reset_trip_repository_cache_for_tests()
    with patch("tests.test_trip_persistence_api.command_itinerary", return_value=private_itinerary()):
        owner, trip_id, revision = create_command_trip()
    yield owner, f"/trips/{trip_id}", revision
    reset_trip_repository_cache_for_tests()


def test_scoped_edit_and_revoke(saved):
    owner, path, revision = saved
    invite = path + "/edit-invite"
    editor = TestClient(app)
    assert editor.post(invite).status_code == 403
    assert owner.post(invite, headers={"Origin": "https://invalid.example"}).status_code == 403
    assert owner.get(path).json()["edit_invite_active"] is False
    created = owner.post(invite)
    assert owner.get(path).json()["edit_invite_active"] is True
    assert created.headers["cache-control"] == "no-store"
    payload = {"token": created.json()["token"]}
    assert owner.post(invite + "/accept", json=payload).json()["role"] == "owner"
    accepted = editor.post(invite + "/accept", json=payload)
    assert accepted.json()["role"] == "editor"
    assert "HttpOnly" in accepted.headers["set-cookie"]
    assert payload["token"] not in accepted.headers["set-cookie"]
    assert editor.post(invite).status_code == editor.post(invite + "/revoke").status_code == 403
    assert editor.get(path + "/imports/capabilities").status_code == 403
    assert editor.get(path + "/revisions").status_code == 200
    assert "PRIVATE-source" in owner.get(path).text
    current = shared_response(editor.get(path))
    shared_response(editor.get(path + "/revisions/" + revision))
    assert current["access_role"] == "editor"
    itinerary = current["itinerary"]
    change = {
        "base_revision_id": revision, "mutation_kind": "route_edit",
        "commands": [{
            "type": "move_stop", "stop_id": stop_id_by_name(itinerary, "豫园"),
            "target_day": 1, "target_block": "morning",
            "placement": {"before_stop_id": stop_id_by_name(itinerary, "上海博物馆")},
        }],
    }
    proposal = shared_response(editor.post(path + "/mutations/preview", json=change))["proposal"]
    apply = path + f"/mutation-proposals/{proposal['id']}/apply"
    for replay in (False, True):
        applied = shared_response(editor.post(
            apply, headers={"X-Idempotency-Key": "shared-route-change"},
            json={"base_revision_id": revision, "proposal_digest": proposal["proposal_digest"]},
        ))
        assert applied["persistence"]["idempotent_replay"] is replay
    assert owner.get(path).json()["current_revision"]["revision_number"] == 2
    assert editor.post(path + "/mutations/preview", json=change).status_code == 409
    target = applied["current_revision"]["id"]
    for replay in (False, True):
        undone = shared_response(editor.post(
            path + f"/revisions/{target}/undo", headers={"X-Idempotency-Key": "shared-undo"},
            json={"base_revision_id": target},
        ))
        assert undone["persistence"]["idempotent_replay"] is replay
    for token in ("PRIVATE-source", "PRIVATE-latest", "PRIVATE-follow-up"):
        assert token in owner.get(path).text
    assert owner.post(invite + "/revoke").json() == {"revoked": True}
    assert editor.get(path).status_code == editor.post(invite + "/accept", json=payload).status_code == 403
    assert owner.get(path).json()["edit_invite_active"] is False
    assert owner.get(path).json()["access_role"] == "owner"


def test_rotation_scope_and_expiry(saved):
    owner, path, _ = saved
    invite = path + "/edit-invite"
    editor = TestClient(app)
    token = {"token": owner.post(invite).json()["token"]}
    _, other_id, _ = create_command_trip()
    assert editor.post(f"/trips/{other_id}/edit-invite/accept", json=token).status_code == 403
    assert editor.post(invite + "/accept", json=token).status_code == 200
    new_token = {"token": owner.post(invite).json()["token"]}
    assert editor.get(path).status_code == editor.post(invite + "/accept", json=token).status_code == 403
    assert editor.post(invite + "/accept", json=new_token).status_code == 200
    with patch("app.trips.edit_invites.time", return_value=9999999999):
        assert editor.get(path).status_code == editor.post(invite + "/accept", json=new_token).status_code == 403
