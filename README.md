# dateuid

Date prefixed unique id. Turn a BSON ObjectId into `YYYYMMDD-HEX`, and back, losslessly.

```python
import dateuid

dateuid.from_objectid("507f1f77bcf86cd799439011")
# '20121017-12a77bcf86cd799439011'
dateuid.to_objectid("20121017-12a77bcf86cd799439011")
# '507f1f77bcf86cd799439011'
```

(`bson.ObjectId` objects and 12 raw bytes are accepted as input; wrap the output with `ObjectId(...)` if you need one.)

## Format

`YYYYMMDD-` + `HEX`, where HEX = time of day (fixed width) + all remaining bits of the id.
Nothing is discarded, so the round trip is exact, the date is human-memorable, and strings sort
chronologically. The date is always **UTC**.

| id         | functions                          | HEX width |
|------------|------------------------------------|-----------|
| ObjectId   | `from_objectid` / `to_objectid`    | 5 + 16    |
| UUIDv7     | `from_uuid7` / `to_uuid7`          | 7 + 20    |
| ULID       | `from_ulid` / `to_ulid`            | 7 + 20    |
| Snowflake  | `from_snowflake` / `to_snowflake`  | 7 + 6 (pass `epoch_ms` if not Twitter's) |
| KSUID      | `from_ksuid` / `to_ksuid`          | 5 + 32    |
| Elasticsearch `_id` | `from_esid` / `to_esid`   | 7 + 18    |

Elasticsearch: only auto-generated `_id`s (20-char base64url Flake IDs) carry a timestamp; ids you
supplied yourself do not. Stored as `timestamp | sequence | MAC`, reversible to the exact original.

`dateuid.parse_date(s)` returns the `datetime.date` prefix. Decoding validates strictly and
raises `ValueError` on malformed input. Zero dependencies.

The string does not record which id type it came from; use the matching `to_*` function.

## Classes

Each id type is a `Codec` subclass (`ObjectId`, `UUID7`, `ULID`, `Snowflake`, `KSUID`, `ElasticsearchId`) with
`encode(native) -> str` and `decode(str) -> native`. The `from_*`/`to_*` functions are shortcuts.
Add a new id type by subclassing `dateuid.Codec` and setting `per_day`, `ts_bits`, `rest_bits`
(and `epoch`), then implementing `parse`/`format`.

## Development

```sh
python -m venv .venv && source .venv/bin/activate
pip install -e '.[test]'    # editable install; no PYTHONPATH needed
pytest
```

## Release

```sh
pip install build twine
python -m build && twine check dist/*
twine upload dist/*
```
