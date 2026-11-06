from app.services.place_identity_resolution import discover_boundary_identities
from tests.test_place_identity_resolution import StaticPoiProvider


def test_boundary_identity_never_becomes_scenic_or_auto_confirmed():
    identities = discover_boundary_identities(direct_user_text="重庆三天，Day1 20:30到江北机场，Day3 16:30离开且14:30前到机场", city="重庆", provider=StaticPoiProvider())
    assert [item.ownership for item in identities] == ["arrival", "departure"]
    assert [item.original_name for item in identities] == ["江北机场", "机场"]
    assert all(item.resolution_status != "verified" for item in identities)
    assert identities[0].stable_id != identities[1].stable_id


def test_unresolved_boundaries_block_readiness_and_projection():
    import pytest
    from app.services.draft_intent_projection import DraftIntentProjectionError, project_confirmed_draft_intent
    from app.trips.intent_contracts import CompileTripIntentRequest, IntentProposalParseResult, compile_source_linked_intent

    text = "重庆三天，Day1 20:30到江北机场，Day3 16:30离开且14:30前到机场"
    identities = discover_boundary_identities(direct_user_text=text, city="重庆", provider=StaticPoiProvider())
    envelope = compile_source_linked_intent(
        trip_id="boundary-test", base_revision_id=None, parent_intent_revision_id=None,
        next_revision_number=1, created_at="2026-10-16T00:00:00Z",
        request=CompileTripIntentRequest(base_intent_revision_id=None, direct_user_text=text),
        parser_result=IntentProposalParseResult(status="success", proposal=None, parser_name="test", parser_version="test"),
        existing_trip_snapshot={}, candidates=[], candidate_workflow_states={}, candidate_preferences={},
        place_identities=identities,
    )
    assert envelope.planner_ready_status.value == "needs_clarification"
    payload = envelope.model_dump(mode="json")
    for identity in identities:
        assert f"clarify:boundary_place_identity_not_verified:{identity.stable_id}" in str(payload)
    with pytest.raises(DraftIntentProjectionError) as raised:
        project_confirmed_draft_intent(envelope)
    assert raised.value.code == "draft_intent_not_planner_ready"
