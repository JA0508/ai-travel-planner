"""Hard departure cutoff validation; no estimated route can satisfy it."""
from datetime import datetime, time, timezone
from types import SimpleNamespace
from math import ceil, isfinite


from app.schemas.itinerary import VerifiedTransferCheck


def validate_departure_transfer(itinerary, boundary, route_lookup):
    return validate_transfer(itinerary, boundary, "departure", route_lookup)


def endpoint(itinerary, boundary, role):
    day = next((day for day in itinerary.days if day.day == boundary.day), None)
    items = [item for block in day.blocks for item in block.items] if day else []
    if not items and boundary.transfer_endpoint is not None:
        explicit = boundary.transfer_endpoint
        return SimpleNamespace(
            latitude=explicit.place.latitude,
            longitude=explicit.place.longitude,
            start_time=explicit.local_time,
            end_time=explicit.local_time,
        )
    if not items:
        raise ValueError(f"{role}_transfer_origin_missing")
    last = min(items, key=lambda item: str(item.start_time)) if role == "arrival" else max(items, key=lambda item: str(item.end_time))
    if last.latitude is None or last.longitude is None:
        raise ValueError(f"{role}_transfer_origin_missing")
    return last


def minutes(value):
    clock = value if isinstance(value, time) else time.fromisoformat(value)
    return clock.hour * 60 + clock.minute + clock.second / 60


def check_deadline(item, boundary, role, duration):
    fits = (minutes(boundary.local_time) + ceil(duration / 60) <= minutes(item.start_time) if role == "arrival" else minutes(item.end_time) + ceil(duration / 60) <= minutes(boundary.arrive_by_time or boundary.local_time))
    if not fits:
        raise ValueError(f"{role}_transfer_late")


def validate_transfer(itinerary, boundary, role, route_lookup):
    last = endpoint(itinerary, boundary, role)
    point = (last.latitude, last.longitude)
    airport = (boundary.place.latitude, boundary.place.longitude)
    origin, destination = (airport, point) if role == "arrival" else (point, airport)
    try:
        route = route_lookup(mode="drive", origin_lat=origin[0], origin_lng=origin[1], dest_lat=destination[0], dest_lng=destination[1])
        duration = route.get("duration_s")
    except Exception as exc:
        raise ValueError(f"{role}_transfer_unverified") from exc
    if route.get("source") != "amap_driving" or isinstance(duration, bool) or not isinstance(duration, (int, float)) or not isfinite(duration) or duration < 0:
        raise ValueError(f"{role}_transfer_unverified")
    if duration == 0 and point != airport:
        raise ValueError(f"{role}_transfer_unverified")
    check_deadline(last, boundary, role, duration)
    return VerifiedTransferCheck(role=role, boundary=boundary, endpoint_latitude=point[0], endpoint_longitude=point[1], duration_seconds=ceil(duration), source="amap_driving", observed_at=datetime.now(timezone.utc))


def stored_transfer_checks_valid(itinerary):
    """Pure guard: changed endpoints require a new lookup through regeneration."""
    intent = itinerary.planning_assumptions.regeneration_intent if itinerary.planning_assumptions else None
    for role in ("arrival", "departure"):
        boundary = getattr(intent, f"{role}_transfer", None)
        if boundary is None:
            continue
        check = next((check for check in itinerary.transfer_checks if check.role == role and check.boundary == boundary), None)
        if check is None:
            return False
        try:
            item = endpoint(itinerary, boundary, role)
            if (item.latitude, item.longitude) != (check.endpoint_latitude, check.endpoint_longitude):
                return False
            if check.duration_seconds == 0 and (item.latitude, item.longitude) != (boundary.place.latitude, boundary.place.longitude):
                return False
            check_deadline(item, boundary, role, check.duration_seconds)
        except ValueError:
            return False
    return True
