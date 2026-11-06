from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.planner.trace import (
    PlannerDecision,
    PlannerDecisionStage,
    PlannerReasonCode,
    PlannerSubjectType,
    PlannerTraceCollector,
)
from app.schemas import AvailabilityWindow, ItineraryRequest, RestaurantInput, ScenicSpotInput, TravelMode, TripDaysInputSource
from app.schemas.itinerary import VerifiedPlaceRef

from .candidates import CandidateType, TripCandidateRecord
from .digests import sha256_digest
from .errors import PlannerHandoffBlockedError
from .intent_contracts import PlaceIdentity, SourceLinkedTripIntentEnvelope


PLANNER_HANDOFF_INPUT_SCHEMA_VERSION = "planner-handoff-input-v1"
PLANNER_HANDOFF_POLICY_VERSION = "planner-handoff-policy-v1"


class PlannerHandoffSourceLink(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject_id: str
    field_id: str
    field_path: str
    provenance_node_ids: list[str] = Field(default_factory=list)
    authority: str
    confirmed: bool


class PlannerHandoffInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = PLANNER_HANDOFF_INPUT_SCHEMA_VERSION
    policy_version: str = PLANNER_HANDOFF_POLICY_VERSION
    trip_id: str
    # A Draft Trip is deliberately not attached to an itinerary revision yet.
    base_trip_revision_id: str | None = None
    intent_revision_id: str
    intent_semantic_digest: str
    intent_lineage_digest: str
    itinerary_request: ItineraryRequest
    source_links: list[PlannerHandoffSourceLink] = Field(default_factory=list)
    rejected_candidate_ids: list[str] = Field(default_factory=list)

    @property
    def digest(self) -> str:
        return sha256_digest(self.model_dump(mode="json"))


@dataclass(frozen=True, slots=True)
class PlannerHandoffBuildResult:
    handoff: PlannerHandoffInput
    field_links_by_candidate_id: dict[str, PlannerHandoffSourceLink]


def build_planner_handoff_input(
    *,
    envelope: SourceLinkedTripIntentEnvelope,
    candidates: list[TripCandidateRecord],
) -> PlannerHandoffBuildResult:
    formal = envelope.formal_contract
    readiness = formal.readiness
    if not formal.formal_contract_verified:
        raise PlannerHandoffBlockedError("formal_contract_not_verified")
    if readiness.status not in {"ready_for_planning", "ready_with_assumptions"}:
        raise PlannerHandoffBlockedError("intent_not_planner_ready")
    if readiness.unresolved_required_field_paths:
        raise PlannerHandoffBlockedError("intent_has_unresolved_required_fields")
    if not formal.destinations:
        raise PlannerHandoffBlockedError("destination_missing")
    if len(formal.destinations) != 1:
        raise PlannerHandoffBlockedError("multi_destination_handoff_not_supported")
    if formal.date_policy is None or formal.date_policy.trip_days is None:
        raise PlannerHandoffBlockedError("trip_days_missing")

    candidate_by_id = {candidate.id: candidate for candidate in candidates}
    source_links = _source_links(envelope)
    source_link_by_field_id = {link.field_id: link for link in source_links}
    candidate_links: dict[str, PlannerHandoffSourceLink] = {}
    scenic: list[ScenicSpotInput] = []
    restaurants: list[RestaurantInput] = []
    fixed_candidate_ids = {
        event.place_candidate_id
        for event in formal.fixed_events
        if event.place_candidate_id is not None
    }

    for preference in [*formal.must_visit_places, *formal.optional_places]:
        candidate = candidate_by_id.get(preference.trip_candidate_id)
        if candidate is None:
            raise PlannerHandoffBlockedError("intent_candidate_missing", candidate_id=preference.trip_candidate_id)
        raw = _candidate_to_raw(candidate, fixed_day=None, fixed_time_start=None, fixed_time_end=None)
        candidate_links[candidate.id] = source_link_by_field_id.get(
            preference.metadata.field_id,
            PlannerHandoffSourceLink(
                subject_id=candidate.id,
                field_id=preference.metadata.field_id,
                field_path=preference.metadata.field_path,
                provenance_node_ids=[],
                authority=preference.metadata.authority,
                confirmed=preference.metadata.confirmation_state in {"user_confirmed", "review_confirmed"},
            ),
        )
        # A fixed event is the same candidate with a stronger execution
        # constraint. It is added below only once, as the fixed item.
        if candidate.id in fixed_candidate_ids:
            continue
        if candidate.candidate_type == CandidateType.MEAL.value:
            restaurants.append(RestaurantInput.model_validate(raw))
        else:
            scenic.append(ScenicSpotInput.model_validate(raw))

    scheduled_place_ids = {
        item.canonical_place_id
        for item in [*scenic, *restaurants]
        if item.canonical_place_id is not None
    }
    for identity in formal.place_identities:
        if identity.ownership != "must":
            continue
        raw = _verified_must_identity_to_raw(identity)
        if raw["canonical_place_id"] in scheduled_place_ids:
            continue
        direct_identity_link = PlannerHandoffSourceLink(
            subject_id=identity.stable_id,
            field_id=f"place_identity:{identity.stable_id}",
            field_path=f"formal_contract.place_identities.{identity.stable_id}",
            provenance_node_ids=[],
            authority="user_confirmed",
            confirmed=True,
        )
        source_links.append(direct_identity_link)
        candidate_links[identity.stable_id] = direct_identity_link
        scenic.append(ScenicSpotInput.model_validate(raw))
        scheduled_place_ids.add(raw["canonical_place_id"])

    for fixed_event in formal.fixed_events:
        raw = _fixed_event_to_raw(
            fixed_event=fixed_event,
            candidate_by_id=candidate_by_id,
            fixed_place_identities=formal.place_identities,
            start_date=formal.date_policy.start_date,
            trip_days=formal.date_policy.trip_days,
        )
        subject_id = raw["candidate_id"]
        if subject_id:
            candidate_links[subject_id] = source_link_by_field_id.get(
                fixed_event.metadata.field_id,
                PlannerHandoffSourceLink(
                    subject_id=subject_id,
                    field_id=fixed_event.metadata.field_id,
                    field_path=fixed_event.metadata.field_path,
                    provenance_node_ids=[],
                    authority=fixed_event.metadata.authority,
                    confirmed=fixed_event.metadata.confirmation_state in {"user_confirmed", "review_confirmed"},
                ),
            )
        if raw["candidate_id"] and raw["candidate_id"] in candidate_by_id and candidate_by_id[raw["candidate_id"]].candidate_type == CandidateType.MEAL.value:
            restaurants.append(RestaurantInput.model_validate(raw))
        else:
            scenic.append(ScenicSpotInput.model_validate(raw))

    availability_windows = _availability_windows(formal, trip_days=formal.date_policy.trip_days)
    preferences = _planner_preferences(formal)
    transfers = {}
    for role in ("arrival", "departure"):
        boundary = getattr(formal, f"{role}_boundary")
        if boundary is not None and boundary.day is not None:
            from app.services.draft_intent_projection import DraftIntentProjectionError, _boundary_transfer
            try:
                transfers[f"{role}_transfer"] = _boundary_transfer(formal, role)
            except DraftIntentProjectionError as error:
                raise PlannerHandoffBlockedError("relative_travel_boundary_requires_verified_transfer", field_id=boundary.metadata.field_id) from error
    city = formal.destinations[0].city_name
    itinerary_request = ItineraryRequest(
        **transfers,
        city=city,
        scenic_spots=scenic,
        restaurants=restaurants,
        arrival_anchor=formal.arrival_boundary.location_text if formal.arrival_boundary else None,
        departure_anchor=formal.departure_boundary.location_text if formal.departure_boundary else None,
        availability_windows=availability_windows,
        preferences=preferences,
        auto_fill_sparse_days=False,
        trip_days=formal.date_policy.trip_days,
        trip_days_source=TripDaysInputSource.EXPLICIT,
        travel_mode=_travel_mode(formal),
    )
    handoff = PlannerHandoffInput(
        trip_id=envelope.trip_id,
        base_trip_revision_id=envelope.base_trip_revision_id,
        intent_revision_id=envelope.id,
        intent_semantic_digest=envelope.semantic_digest or envelope.content_digest,
        intent_lineage_digest=envelope.lineage_digest or envelope.content_digest,
        itinerary_request=itinerary_request,
        source_links=source_links,
        rejected_candidate_ids=[item.trip_candidate_id for item in formal.avoid_places],
    )
    return PlannerHandoffBuildResult(handoff=handoff, field_links_by_candidate_id=candidate_links)


def record_handoff_trace_context(
    collector: PlannerTraceCollector,
    *,
    handoff: PlannerHandoffInput,
    candidate_links: dict[str, PlannerHandoffSourceLink],
) -> None:
    for link in handoff.source_links:
        collector.record_decision(
            stage=PlannerDecisionStage.INTENT_NORMALIZATION,
            subject_type=PlannerSubjectType.INTENT,
            subject_id=link.subject_id,
            decision=PlannerDecision.ACCEPTED,
            reason_codes=[PlannerReasonCode.ACCEPTED_INPUT_CANDIDATE],
            metrics={"field_path": link.field_path, "authority": link.authority, "confirmed": link.confirmed},
            evidence_refs=[f"intent_field:{link.field_id}", *[f"provenance:{node_id}" for node_id in link.provenance_node_ids]],
        )
    for candidate_id in handoff.rejected_candidate_ids:
        collector.record_decision(
            stage=PlannerDecisionStage.CANDIDATE_VALIDATION,
            subject_type=PlannerSubjectType.CANDIDATE,
            subject_id=candidate_id,
            decision=PlannerDecision.REJECTED,
            reason_codes=[PlannerReasonCode.REJECTED_USER_EXCLUSION],
            evidence_refs=[f"trip_candidate:{candidate_id}"],
        )


def attach_handoff_source_links(
    itinerary,
    *,
    candidate_links: dict[str, PlannerHandoffSourceLink],
    collector: PlannerTraceCollector,
):
    """Attach formal-contract provenance to the frozen scheduled-item snapshot."""
    updated_days = []
    for day in itinerary.days:
        updated_blocks = []
        for block in day.blocks:
            updated_items = []
            for item in block.items:
                link = candidate_links.get(item.candidate_id or "")
                if link is None:
                    updated_items.append(item)
                    continue
                updated_item = item.model_copy(
                    update={
                        "source_label": "Confirmed intent candidate",
                        "source_reason": f"Confirmed intent field {link.field_path} was accepted by the deterministic planner.",
                        "candidate_provenance": {
                            "intent_field_id": link.field_id,
                            "intent_field_path": link.field_path,
                            "provenance_node_ids": link.provenance_node_ids,
                            "authority": link.authority,
                            "confirmed": link.confirmed,
                        },
                    }
                )
                collector.record_decision(
                    stage=PlannerDecisionStage.SCHEDULE_COMMIT,
                    subject_type=PlannerSubjectType.SCHEDULED_ITEM,
                    subject_id=updated_item.stable_id or updated_item.candidate_id or updated_item.name,
                    decision=PlannerDecision.ACCEPTED,
                    reason_codes=[PlannerReasonCode.ACCEPTED_RANKED_CANDIDATE],
                    metrics={
                        "candidate_id": updated_item.candidate_id,
                        "intent_field_id": link.field_id,
                        "day": updated_item.day,
                    },
                    evidence_refs=[
                        f"intent_field:{link.field_id}",
                        *[f"provenance:{node_id}" for node_id in link.provenance_node_ids],
                    ],
                )
                updated_items.append(updated_item)
            updated_blocks.append(block.model_copy(update={"items": updated_items}))
        updated_days.append(day.model_copy(update={"blocks": updated_blocks}))
    return itinerary.model_copy(update={"days": updated_days})


def _candidate_to_raw(
    candidate: TripCandidateRecord,
    *,
    fixed_day: int | None,
    fixed_time_start: time | None,
    fixed_time_end: time | None,
    reserved_duration_minutes: int | None = None,
) -> dict[str, Any]:
    if not candidate.canonical_place_id or candidate.coordinates is None:
        raise PlannerHandoffBlockedError("intent_candidate_identity_not_verified", candidate_id=candidate.id)
    return {
        "name": candidate.display_name,
        "candidate_id": candidate.id,
        "canonical_place_id": candidate.canonical_place_id,
        "resolved_latitude": candidate.coordinates["latitude"],
        "resolved_longitude": candidate.coordinates["longitude"],
        "resolved_duration_minutes": reserved_duration_minutes or candidate.estimated_duration_minutes,
        "fixed_day": fixed_day,
        "fixed_time_start": fixed_time_start,
        "fixed_time_end": fixed_time_end,
    }


def _fixed_event_to_raw(
    *,
    fixed_event,
    candidate_by_id: dict[str, TripCandidateRecord],
    fixed_place_identities: list[PlaceIdentity],
    start_date: date | None,
    trip_days: int,
) -> dict[str, Any]:
    fixed_day = fixed_event.fixed_day
    if fixed_event.start_at is not None:
        if start_date is None:
            raise PlannerHandoffBlockedError("fixed_event_requires_date_policy", field_id=fixed_event.metadata.field_id)
        fixed_day = (fixed_event.start_at.date() - start_date).days + 1
    if fixed_day is None or fixed_day < 1 or fixed_day > trip_days:
        raise PlannerHandoffBlockedError("fixed_event_outside_trip", field_id=fixed_event.metadata.field_id)
    start = fixed_event.start_at.time() if fixed_event.start_at else None
    end = fixed_event.end_at.time() if fixed_event.end_at else None
    if fixed_event.start_at is None and fixed_event.end_at is None:
        try:
            start = time.fromisoformat(fixed_event.fixed_time_start) if fixed_event.fixed_time_start is not None else None
            end = time.fromisoformat(fixed_event.fixed_time_end) if fixed_event.fixed_time_end is not None else None
        except ValueError as exc:
            raise PlannerHandoffBlockedError("fixed_event_time_range_invalid", field_id=fixed_event.metadata.field_id) from exc
    if (start is None) != (end is None):
        raise PlannerHandoffBlockedError("fixed_event_time_range_incomplete", field_id=fixed_event.metadata.field_id)
    reserved_duration_minutes = None
    if start is not None and end is not None:
        reserved_duration_minutes = (end.hour * 60 + end.minute) - (start.hour * 60 + start.minute)
        if reserved_duration_minutes <= 0 or start.tzinfo is not None or end.tzinfo is not None:
            raise PlannerHandoffBlockedError("fixed_event_time_range_invalid", field_id=fixed_event.metadata.field_id)
    if fixed_event.place_candidate_id:
        candidate = candidate_by_id.get(fixed_event.place_candidate_id)
        if candidate is None:
            raise PlannerHandoffBlockedError("fixed_event_candidate_missing", candidate_id=fixed_event.place_candidate_id)
        return _candidate_to_raw(
            candidate,
            fixed_day=fixed_day,
            fixed_time_start=start,
            fixed_time_end=end,
            reserved_duration_minutes=reserved_duration_minutes,
        )
    matching_identities = [
        identity
        for identity in fixed_place_identities
        if identity.ownership == "fixed"
        and (identity.fixed_event_id == fixed_event.event_id or identity.stable_id == fixed_event.event_id)
    ]
    if not matching_identities and len(fixed_place_identities) == 1 and fixed_place_identities[0].ownership == "fixed":
        matching_identities = list(fixed_place_identities)
    identity = matching_identities[0] if len(matching_identities) == 1 else None
    if (
        identity is not None
        and identity.resolution_status == "verified"
        and identity.provider == "amap"
        and identity.provider_place_id
        and identity.canonical_name
        and identity.latitude is not None
        and identity.longitude is not None
    ):
        return {
            "name": identity.canonical_name,
            "candidate_id": identity.stable_id,
            "canonical_place_id": identity.provider_place_id,
            "resolved_latitude": identity.latitude,
            "resolved_longitude": identity.longitude,
            "resolved_duration_minutes": reserved_duration_minutes,
            "fixed_day": fixed_day,
            "fixed_time_start": start,
            "fixed_time_end": end,
            "intent_ownership": "user_must",
            "verified_place": VerifiedPlaceRef(
                stable_id=identity.stable_id,
                original_name=identity.original_name,
                canonical_name=identity.canonical_name,
                provider=identity.provider,
                provider_place_id=identity.provider_place_id,
                latitude=identity.latitude,
                longitude=identity.longitude,
                category=identity.category,
                source_fragment_ids=identity.source_fragment_ids,
            ),
        }
    raise PlannerHandoffBlockedError(
        "fixed_event_identity_not_verified",
        field_id=fixed_event.metadata.field_id,
    )


def _verified_must_identity_to_raw(identity: PlaceIdentity) -> dict[str, Any]:
    if (
        identity.resolution_status != "verified"
        or identity.provider != "amap"
        or not identity.provider_place_id
        or not identity.canonical_name
        or identity.latitude is None
        or identity.longitude is None
    ):
        raise PlannerHandoffBlockedError(
            "must_place_identity_not_verified",
            place_stable_id=identity.stable_id,
        )
    return {
        "name": identity.canonical_name,
        "candidate_id": identity.stable_id,
        "canonical_place_id": identity.provider_place_id,
        "resolved_latitude": identity.latitude,
        "resolved_longitude": identity.longitude,
        "intent_ownership": "user_must",
        "verified_place": VerifiedPlaceRef(
            stable_id=identity.stable_id,
            original_name=identity.original_name,
            canonical_name=identity.canonical_name,
            provider=identity.provider,
            provider_place_id=identity.provider_place_id,
            latitude=identity.latitude,
            longitude=identity.longitude,
            category=identity.category,
            source_fragment_ids=identity.source_fragment_ids,
        ),
    }


def _availability_windows(formal, *, trip_days: int) -> list[AvailabilityWindow]:
    windows: list[AvailabilityWindow] = []
    start_date = formal.date_policy.start_date if formal.date_policy else None
    for window in formal.availability_windows:
        if window.day is None and start_date is None:
            raise PlannerHandoffBlockedError("availability_window_requires_date_policy", field_id=window.metadata.field_id)
        day = window.day if window.day is not None else (window.date - start_date).days + 1
        if day < 1 or day > trip_days or window.crosses_midnight:
            raise PlannerHandoffBlockedError("availability_window_outside_supported_range", field_id=window.metadata.field_id)
        windows.append(AvailabilityWindow(day=day, available_start=window.start_time.strftime("%H:%M") if window.start_time else None, available_end=window.end_time.strftime("%H:%M") if window.end_time else None))
    for boundary, is_arrival in ((formal.arrival_boundary, True), (formal.departure_boundary, False)):
        if boundary is None:
            continue
        if boundary.day is not None:
            day = boundary.day
        elif start_date is not None:
            day = (boundary.local_datetime.date() - start_date).days + 1
        else:
            day = 1 if is_arrival else trip_days
        if day < 1 or day > trip_days:
            raise PlannerHandoffBlockedError("travel_boundary_outside_trip", field_id=boundary.metadata.field_id)
        value = (boundary.local_time or boundary.local_datetime.time()).strftime("%H:%M")
        windows.append(AvailabilityWindow(day=day, available_start=value if is_arrival else None, available_end=None if is_arrival else value))
    return windows


def _planner_preferences(formal) -> list[str]:
    values: list[str] = []
    if formal.pace:
        values.append({"relaxed": "不要太赶", "balanced": "节奏均衡", "intensive": "行程紧凑"}[formal.pace.value])
    values.extend(item.preference_text for item in formal.meal_preferences if item.preference != "avoid")
    values.extend(item.description for item in formal.traveler_needs)
    values.extend(item.exclusion_text for item in formal.exclusions)
    return values


def _travel_mode(formal) -> TravelMode | None:
    modes = {item.mode for item in formal.transport_preferences if item.preference in {"prefer", "require"}}
    if "drive" in modes or "taxi" in modes or "ride_hailing" in modes:
        return TravelMode.CAR
    if "rail" in modes:
        return TravelMode.RAIL
    if "flight" in modes:
        return TravelMode.AIRPLANE
    return None


def _source_links(envelope: SourceLinkedTripIntentEnvelope) -> list[PlannerHandoffSourceLink]:
    links: list[PlannerHandoffSourceLink] = []
    node_ids_by_field: dict[str, list[str]] = {}
    for node in envelope.provenance_graph.nodes:
        if node.field_path:
            node_ids_by_field.setdefault(node.field_path, []).append(node.node_id)
    for field in envelope.fields:
        if field.status.value != "selected":
            continue
        links.append(
            PlannerHandoffSourceLink(
                subject_id=field.field_id,
                field_id=field.field_id,
                field_path=field.field_path,
                provenance_node_ids=sorted(node_ids_by_field.get(field.field_path, [])),
                authority=max((ref.authority.value for ref in field.source_refs), default="legacy_unknown"),
                confirmed=field.confirmed_by_user,
            )
        )
    return links
