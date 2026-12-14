"""dateuid - date prefixed unique id.

Turn timestamp-carrying ids (BSON ObjectId, UUIDv7, ULID, Snowflake, KSUID, Elasticsearch _id)
into ``YYYYMMDD-HEX`` and back, losslessly.

HEX is the time of day (fixed width, in the id's native unit) followed by every
remaining bit of the id (fixed width). Nothing is dropped, so the conversion is
exactly reversible and strings sort chronologically. Dates are UTC.
"""

from __future__ import annotations

from .core import Codec, parse_date
from .ids import KSUID, ULID, UUID7, ElasticsearchId, ObjectId, Snowflake

__version__ = "0.1.0"

__all__ = [
    "Codec", "ObjectId", "UUID7", "ULID", "Snowflake", "KSUID", "ElasticsearchId",
    "parse_date",
    "from_objectid", "to_objectid",
    "from_uuid7", "to_uuid7",
    "from_ulid", "to_ulid",
    "from_snowflake", "to_snowflake",
    "from_ksuid", "to_ksuid",
    "from_esid", "to_esid",
]

_objectid, _uuid7, _ulid, _ksuid = ObjectId(), UUID7(), ULID(), KSUID()
_esid = ElasticsearchId()

# Function shortcuts for the common case.
from_objectid, to_objectid = _objectid.encode, _objectid.decode
from_uuid7, to_uuid7 = _uuid7.encode, _uuid7.decode
from_ulid, to_ulid = _ulid.encode, _ulid.decode
from_ksuid, to_ksuid = _ksuid.encode, _ksuid.decode
from_esid, to_esid = _esid.encode, _esid.decode


def from_snowflake(sid: int, epoch_ms: int = Snowflake.TWITTER_EPOCH_MS) -> str:
    return Snowflake(epoch_ms).encode(sid)


def to_snowflake(s: str, epoch_ms: int = Snowflake.TWITTER_EPOCH_MS) -> int:
    return Snowflake(epoch_ms).decode(s)
