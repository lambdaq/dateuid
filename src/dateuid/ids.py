"""Concrete codecs for the supported id types."""

from __future__ import annotations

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
