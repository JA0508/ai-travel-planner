from datetime import datetime, timezone
from time import time
from typing import Literal

from pydantic import BaseModel, Field, SecretStr

from .access import generate_capability, hash_capability, verify_capability
from .errors import TripAccessDeniedError
from .repository import TripRepository


class EditInvite(BaseModel):
    token: str
    expires_at: datetime


class AcceptEditInvite(BaseModel):
    token: SecretStr = Field(min_length=43, max_length=43)


class InviteAccess(BaseModel):
    role: Literal["owner", "editor"]


def editor_session(token: str) -> str:
    return hash_capability(f"editor-session:{token}")


def require_saved_owner(repository: TripRepository, trip_id: str, capability: str | None) -> None:
    trip = repository.get_trip(trip_id)
    if not trip.current_revision_id or not verify_capability(capability, trip.capability_hash):
        raise TripAccessDeniedError()


def issue_invite(repository: TripRepository, trip_id: str, capability: str | None) -> EditInvite:
    require_saved_owner(repository, trip_id, capability)
    token = generate_capability()
    expiry = int(time()) + 7 * 24 * 3600
    repository.replace_edit_invite(trip_id, hash_capability(editor_session(token)), expiry)
    return EditInvite(token=token, expires_at=datetime.fromtimestamp(expiry, timezone.utc))


def require_editor(repository: TripRepository, trip_id: str, session: str | None) -> None:
    grant = repository.get_edit_invite(trip_id) if session else None
    if not grant or grant[1] <= time() or not verify_capability(session, grant[0]):
        raise TripAccessDeniedError()


def invite_active(repository: TripRepository, trip_id: str) -> bool:
    grant = repository.get_edit_invite(trip_id)
    return grant is not None and grant[1] > time()
