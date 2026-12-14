import os
import uuid

import pytest

import dateuid as du


def test_objectid_known():
    # 0x507f1f77 = 2012-10-17 21:13:27 UTC
    oid = "507f1f77bcf86cd799439011"
    s = du.from_objectid(oid)
    assert s == "20121017-12a77" + "bcf86cd799439011"
    assert du.to_objectid(s) == oid
    assert du.parse_date(s).isoformat() == "2012-10-17"


def test_objectid_inputs():
    raw = bytes.fromhex("507f1f77bcf86cd799439011")

    class Fake:
        binary = raw

    assert du.from_objectid(Fake()) == du.from_objectid(raw)


def test_objectid_roundtrip_random():
    for _ in range(2000):
        h = os.urandom(12).hex()
        assert du.to_objectid(du.from_objectid(h)) == h


def test_objectid_extremes():
    for h in ("0" * 24, "f" * 24, "00015180" + "0" * 16, "00015180" + "f" * 16):
        assert du.to_objectid(du.from_objectid(h)) == h


def test_sortable():
    a = du.from_objectid("00015180" + "0" * 16)
    b = du.from_objectid("0001517f" + "f" * 16)
    assert b < a


def test_uuid7_ulid_roundtrip():
    for _ in range(500):
        n = int.from_bytes(os.urandom(16), "big")
        n = (n & ~(0xF << 76)) | (7 << 76)
        n = (n & ~(0x3 << 62)) | (0x2 << 62)
        n &= (1 << 128) - 1
        n &= ~(0xFFFF << 112)  # keep year < 9999
        n |= 0x0190 << 112
        u = uuid.UUID(int=n)
        s = du.from_uuid7(u)
        assert du.to_uuid7(s) == u
        assert du.from_ulid(du.to_ulid(s)) == s


def test_ulid_known():
    ulid = "01ARZ3NDEKTSV4RRFFQ69G5FAV"
    s = du.from_ulid(ulid)
    assert du.parse_date(s).isoformat() == "2016-07-30"
    assert du.to_ulid(s) == ulid


def test_snowflake():
    sid = 1541815603606036480  # a tweet id
    s = du.from_snowflake(sid)
    assert du.parse_date(s).isoformat() == "2022-06-28"
    assert du.to_snowflake(s) == sid
    assert du.to_snowflake(du.from_snowflake(0)) == 0


def test_ksuid():
    k = "0ujtsYcgvSTl8PAuAdqWYSMnLOv"
    s = du.from_ksuid(k)
    assert du.parse_date(s).isoformat() == "2017-10-10"
    assert du.to_ksuid(s) == k


@pytest.mark.parametrize(
    "bad",
    [
        "", "20121017", "20121017-", "20121017-zz", "20121317-4ce87" + "0" * 16,
        "20121017-4ce87" + "0" * 15, "20121017-4ce87" + "0" * 17,
        "20121017-ffffff" + "0" * 15,  # offset >= 86400
    ],
)
def test_bad_input(bad):
    with pytest.raises(ValueError):
        du.to_objectid(bad)


def test_objectid_out_of_range():
    with pytest.raises(ValueError):
        du.to_objectid("21070101-00000" + "0" * 16)
    with pytest.raises(ValueError):
        du.from_objectid("abc")


def _es_reference(ts, seq, mac):
    """Independent transcription of Elasticsearch's TimeBasedUUIDGenerator."""
    import base64

    b = bytes([
        seq & 0xFF, (seq >> 16) & 0xFF,
        (ts >> 16) & 0xFF, (ts >> 24) & 0xFF, (ts >> 32) & 0xFF, (ts >> 40) & 0xFF,
        *mac,
        (ts >> 8) & 0xFF, (seq >> 8) & 0xFF, ts & 0xFF,
    ])
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def test_esid():
    from datetime import datetime, timezone

    ts = int(datetime(2024, 3, 5, 12, 30, 15, 123000, tzinfo=timezone.utc).timestamp() * 1000)
    mac = bytes.fromhex("0a1b2c3d4e5f")
    es = _es_reference(ts, 0xABCDEF, mac)
    s = du.from_esid(es)
    assert du.parse_date(s).isoformat() == "2024-03-05"
    assert s.endswith("abcdef0a1b2c3d4e5f")
    assert du.to_esid(s) == es


def test_esid_roundtrip_random():
    for _ in range(2000):
        es = _es_reference(
            int.from_bytes(os.urandom(6), "big") % (1 << 45),
            int.from_bytes(os.urandom(3), "big"),
            os.urandom(6),
        )
        assert du.to_esid(du.from_esid(es)) == es


def test_esid_bad():
    for bad in ("short", "!" * 20, "a" * 21):
        with pytest.raises(ValueError):
            du.from_esid(bad)
