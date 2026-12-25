"""Five-minute observations in the local demo Firestore. Adapted from stip_firebase."""
import os
import re
from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
from typing import Annotated, Literal

from google.api_core.exceptions import AlreadyExists
from google.auth.credentials import AnonymousCredentials
from google.cloud import firestore
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, field_validator


Identifier = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9._ -]{0,95}$")]
MAX_INTEGER = 2**63 - 1  # Firestore integer range


class Reading(BaseModel):
    model_config = ConfigDict(extra="forbid")

    roadId: Identifier
    deviceId: Identifier
    windowEnd: AwareDatetime
    count: int = Field(strict=True, ge=0, le=MAX_INTEGER)
    observedLanes: int = Field(strict=True, ge=1, le=MAX_INTEGER)
    source: Literal["measured", "simulated"]
    speedKmh: float | None = Field(default=None, strict=True, ge=0, allow_inf_nan=False)

    @field_validator("windowEnd")
    @classmethod
    def completed_window(cls, end: datetime) -> datetime:
        end = end.astimezone(timezone.utc)
        if end.minute % 5 or end.second or end.microsecond or end > datetime.now(timezone.utc):
            raise ValueError("Use the end of a completed five-minute UTC window.")
        return end


class EmulatorConfigurationError(RuntimeError):
    pass


class ConflictingReading(ValueError):
    pass


@lru_cache(maxsize=1)
def local_client() -> firestore.Client:
    host = os.environ.get("FIRESTORE_EMULATOR_HOST", "")
    if not re.fullmatch(r"(127\.0\.0\.1|localhost|\[::1\]):[0-9]{1,5}", host):
        raise EmulatorConfigurationError("Set FIRESTORE_EMULATOR_HOST to the local Firestore host:port.")
    return firestore.Client(project="demo-stip", credentials=AnonymousCredentials())


def observations(db, road):
    return db.collection("roads").document(road).collection("observations")


def save_window(db, reading: Reading) -> bool:
    data = reading.model_dump()
    data.update(windowSeconds=300, flowVehHourLane=12.0 * reading.count / reading.observedLanes)
    identity = f"{reading.deviceId}|{reading.source}|{reading.windowEnd.isoformat()}"
    ref = observations(db, reading.roadId).document(sha256(identity.encode()).hexdigest())
    try:
        ref.create(data, retry=None, timeout=10)
        return True
    except AlreadyExists:
        if ref.get(retry=None, timeout=10).to_dict() != data:
            raise ConflictingReading("A different reading already occupies this device window.") from None
        return False


def read_latest(db, road: str, limit: int = 12):
    if type(limit) is not int or not 1 <= limit <= 288:
        raise ValueError("Choose a limit between 1 and 288.")
    query = observations(db, road).order_by("windowEnd", direction=firestore.Query.DESCENDING)
    return [doc.to_dict() for doc in query.limit(limit).stream(retry=None, timeout=10)]
