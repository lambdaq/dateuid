"""Concrete codecs for the supported id types."""

from __future__ import annotations

import base64
import re
import uuid
from typing import Union

from .core import BaseN, Codec

SEC_DAY = 86_400
MS_DAY = 86_400_000


class ObjectId(Codec):
    """BSON ObjectId: 32-bit seconds | 64 bits (random + counter)."""

    per_day, ts_bits, rest_bits = SEC_DAY, 32, 64

    def parse(self, value) -> int:  # bson.ObjectId | 24-char hex | 12 bytes
        if hasattr(value, "binary"):
            raw = value.binary
        elif isinstance(value, (bytes, bytearray)):
            raw = bytes(value)
        elif isinstance(value, str):
            if len(value.strip()) != 24:
                raise ValueError(f"ObjectId must be 24 hex digits: {value!r}")
            raw = bytes.fromhex(value.strip())
        else:
            raise TypeError(f"unsupported ObjectId type: {type(value).__name__}")
        if len(raw) != 12:
            raise ValueError("ObjectId must be 12 bytes")
        return int.from_bytes(raw, "big")

    def format(self, n: int) -> str:
        return f"{n:024x}"


class UUID7(Codec):
    """UUIDv7: 48-bit unix ms | 80 bits (version/variant bits kept as-is)."""

    per_day, ts_bits, rest_bits = MS_DAY, 48, 80

    def parse(self, value: Union[uuid.UUID, str]) -> int:
        u = value if isinstance(value, uuid.UUID) else uuid.UUID(value)
        if u.version != 7:
            raise ValueError(f"not a UUIDv7: {u}")
        return u.int

    def format(self, n: int) -> uuid.UUID:
        u = uuid.UUID(int=n)
        if u.version != 7:
            raise ValueError("payload is not a UUIDv7")
        return u


class ULID(Codec):
    """ULID: 48-bit unix ms | 80 bits, Crockford base32."""

    per_day, ts_bits, rest_bits = MS_DAY, 48, 80
    base32 = BaseN("0123456789ABCDEFGHJKMNPQRSTVWXYZ", 26)

    def parse(self, value: str) -> int:
        return self.base32.to_int(value.upper())

    def format(self, n: int) -> str:
        return self.base32.to_str(n)


class Snowflake(Codec):
    """Snowflake: 41-bit ms since a custom epoch | 22 bits (worker + sequence).

    The default epoch is Twitter's; pass your own ``epoch_ms`` otherwise.
    """

    per_day, ts_bits, rest_bits = MS_DAY, 41, 22
    TWITTER_EPOCH_MS = 1_288_834_974_657

    def __init__(self, epoch_ms: int = TWITTER_EPOCH_MS) -> None:
        self.epoch = epoch_ms

    def parse(self, value: int) -> int:
        return int(value)

    def format(self, n: int) -> int:
        return n


class KSUID(Codec):
    """KSUID (Segment): 32-bit seconds since 2014-05-13 | 128 bits, base62."""

    per_day, ts_bits, rest_bits = SEC_DAY, 32, 128
    epoch = 1_400_000_000
    base62 = BaseN(
        "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz", 27
    )

    def parse(self, value: str) -> int:
        return self.base62.to_int(value)

    def format(self, n: int) -> str:
        return self.base62.to_str(n)


class ElasticsearchId(Codec):
    """Elasticsearch auto-generated ``_id`` (Flake ID, 20-char base64url).

    The 15 raw bytes are a shuffled mix of a 48-bit unix-ms timestamp, a 24-bit
    sequence number and a 6-byte MAC; see ``TimeBasedUUIDGenerator``. Only
    auto-generated ids qualify, not ids you supplied yourself. The canonical
    form here is ``timestamp | sequence | mac``.
    """

    per_day, ts_bits, rest_bits = MS_DAY, 48, 72
    pattern = re.compile(r"[A-Za-z0-9_-]{20}")

    def parse(self, value: str) -> int:
        s = value.strip()
        if not self.pattern.fullmatch(s):
            raise ValueError(f"not an Elasticsearch auto-generated _id: {value!r}")
        b = base64.urlsafe_b64decode(s)  # 20 chars -> 15 bytes, no padding needed
        seq = b[0] | b[13] << 8 | b[1] << 16
        ts = b[14] | b[12] << 8 | b[2] << 16 | b[3] << 24 | b[4] << 32 | b[5] << 40
        mac = int.from_bytes(b[6:12], "big")
        return ts << 72 | seq << 48 | mac

    def format(self, n: int) -> str:
        ts = n >> 72
        seq = (n >> 48) & 0xFFFFFF
        b = bytearray(15)
        b[0], b[1] = seq & 0xFF, seq >> 16
        b[2], b[3], b[4], b[5] = (ts >> 16) & 0xFF, (ts >> 24) & 0xFF, (ts >> 32) & 0xFF, ts >> 40
        b[6:12] = (n & ((1 << 48) - 1)).to_bytes(6, "big")
        b[12], b[13], b[14] = (ts >> 8) & 0xFF, (seq >> 8) & 0xFF, ts & 0xFF
        return base64.urlsafe_b64encode(bytes(b)).decode()
