"""Generic machinery: an id is an integer ``(timestamp - epoch) << rest_bits | rest``."""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Tuple

EPOCH = date(1970, 1, 1)
_PATTERN = re.compile(r"(\d{4})(\d{2})(\d{2})-([0-9a-fA-F]+)")


def split(s: str) -> Tuple[date, str]:
    """Split a dateuid string into its (UTC) date and hex body."""
    if not isinstance(s, str):
        raise TypeError(f"expected str, got {type(s).__name__}")
    m = _PATTERN.fullmatch(s.strip())
    if not m:
        raise ValueError(f"not a dateuid: {s!r}")
    return date(int(m[1]), int(m[2]), int(m[3])), m[4]  # ValueError if invalid


def parse_date(s: str) -> date:
    """Return the (UTC) date prefix of a dateuid string."""
    return split(s)[0]


class Codec:
    """Base class: converts between an integer id and ``YYYYMMDD-HEX``.

    Subclasses set the layout attributes and implement :meth:`parse` and
    :meth:`format` (native id <-> int) plus the public ``encode``/``decode``.

    Attributes:
        per_day:   timestamp units in one UTC day (86_400 for s, 86_400_000 for ms)
        ts_bits:   width of the timestamp field inside the integer id
        rest_bits: width of everything below the timestamp
        epoch:     timestamp offset from the unix epoch, in the same units
    """

    per_day: int
    ts_bits: int
    rest_bits: int
    epoch: int = 0

    # --- native <-> int (override) ---
    def parse(self, value):  # type: ignore[no-untyped-def]
        raise NotImplementedError

    def format(self, n: int):  # type: ignore[no-untyped-def]
        raise NotImplementedError

    # --- public API ---
    def encode(self, value) -> str:  # type: ignore[no-untyped-def]
        """Native id -> ``YYYYMMDD-HEX``."""
        return self.int_to_str(self.parse(value))

    def decode(self, s: str):  # type: ignore[no-untyped-def]
        """``YYYYMMDD-HEX`` -> native id."""
        return self.format(self.str_to_int(s))

    # --- layout ---
    @property
    def time_digits(self) -> int:
        return len(f"{self.per_day - 1:x}")

    @property
    def rest_digits(self) -> int:
        return -(-self.rest_bits // 4)

    def int_to_str(self, n: int) -> str:
        if not 0 <= n < 1 << (self.ts_bits + self.rest_bits):
            raise ValueError("id out of range")
        ts = (n >> self.rest_bits) + self.epoch
        rest = n & ((1 << self.rest_bits) - 1)
        days, off = divmod(ts, self.per_day)
        try:
            d = EPOCH + timedelta(days=days)
        except OverflowError:
            raise ValueError("timestamp beyond year 9999") from None
        if d < EPOCH:
            raise ValueError("timestamp before 1970 is not supported")
        return (
            f"{d.year:04d}{d.month:02d}{d.day:02d}-"
            f"{off:0{self.time_digits}x}{rest:0{self.rest_digits}x}"
        )

    def str_to_int(self, s: str) -> int:
        d, body = split(s)
        tw, rd = self.time_digits, self.rest_digits
        if len(body) != tw + rd:
            raise ValueError(
                f"bad length: expected {tw + rd} hex digits, got {len(body)}"
            )
        off = int(body[:tw], 16)
        rest = int(body[tw:], 16)
        if off >= self.per_day or rest >> self.rest_bits:
            raise ValueError(f"value out of range: {s!r}")
        ts = (d - EPOCH).days * self.per_day + off
        delta = ts - self.epoch
        if not 0 <= delta < 1 << self.ts_bits:
            raise ValueError(f"timestamp out of range for this id type: {s!r}")
        return (delta << self.rest_bits) | rest


class BaseN:
    """Fixed-length big-endian positional encoding with a custom alphabet."""

    def __init__(self, alphabet: str, length: int) -> None:
        self.alphabet = alphabet
        self.length = length

    def to_int(self, s: str) -> int:
        s = s.strip()
        if len(s) != self.length:
            raise ValueError(f"expected {self.length} characters, got {len(s)}")
        n = 0
        for c in s:
            i = self.alphabet.find(c)
            if i < 0:
                raise ValueError(f"invalid character {c!r}")
            n = n * len(self.alphabet) + i
        return n

    def to_str(self, n: int) -> str:
        base = len(self.alphabet)
        out = []
        for _ in range(self.length):
            n, r = divmod(n, base)
            out.append(self.alphabet[r])
        if n:
            raise ValueError("value too large")
        return "".join(reversed(out))

