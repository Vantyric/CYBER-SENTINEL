"""The server may infer a count only from a non-full page with known position."""

import pytest
import sqlalchemy as sa

from backend import db, search


@pytest.mark.parametrize(
    "rows,page,returned,reads",
    [(0, 1, 0, 1), (1, 1, 1, 1), (2, 1, 2, 2), (3, 2, 1, 1), (4, 2, 2, 2), (3, 3, 0, 2)],
)
def test_count_inference(rows, page, returned, reads):
    engine = sa.create_engine("sqlite://")
    db.Base.metadata.create_all(engine)
    with db.Session(engine) as session:
        session.add(db.Source(id=1, fingerprint="lab"))
        session.flush()
        for i in range(rows + 1):
            session.add(
                db.Event(
                    batch=1,
                    fingerprint=str(i),
                    timestamp="2026-01-01T00:00:00Z",
                    data={"message": "match" if i < rows else "other"},
                )
            )
        session.commit()
        queries = []

        @sa.event.listens_for(engine, "before_cursor_execute")
        def capture(conn, cursor, statement, params, context, many):
            queries.append(statement)

        result = search.search(session, "events", {"q": "match", "page": page, "limit": 2})
        assert result["total"] == rows
        assert len(result["items"]) == returned
        assert len(queries) == reads
    engine.dispose()


def test_exact_event_addresses_and_saved_hunt_agree_with_intake(api):
    raw = (
        b'{"timestamp":1799000000,"host":"a","event_type":"service",'
        b'"source_ip":"192.0.2.9","destination_ip":"2001:db8::a"}\n'
        b'{"timestamp":1799000001,"host":"b","event_type":"service",'
        b'"source_ip":"192.0.2.10","destination_ip":"2001:db8::b"}'
    )
    result = api.post("ingest?format=jsonl", files={"file": ("sample.jsonl", raw)})
    assert result.raise_for_status().json()["accepted"] == 2
    criteria = []
    for field, value in (
        ("source_ip", "::ffff:192.0.2.9"),
        ("destination_ip", "2001:0DB8:0:0:0:0:0:000A"),
    ):
        term = f"{field}:{value}"
        criteria.append(term)
        for params in ({field: value}, {"q": term}):
            page = api.get("events", params=params).raise_for_status().json()
            assert page["total"] == 1 and page["items"][0]["host"] == "a"
    for other in ("source_ip:invalid", "destination_ip:2001:db8::c"):
        assert api.get("events", params={"q": other}).raise_for_status().json()["total"] == 0
    hunt = api.post("hunts", json={"title": "Addresses", "q": " ".join(criteria)})
    path = f"hunts/{hunt.raise_for_status().json()['id']}/promote"
    assert api.post(path, json={"event_ids": [2]}).status_code == 409
    assert api.post(path, json={"event_ids": [1]}).raise_for_status().json()["event_ids"] == [1]
