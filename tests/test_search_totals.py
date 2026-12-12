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
