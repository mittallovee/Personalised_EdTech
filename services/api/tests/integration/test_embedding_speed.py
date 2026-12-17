"""M11 11c (F-04, test T95): how long an exact Find similar search takes, and how big the vectors
are, on made-up vectors (design note M11-D3; Phase 2 plan D3).

The search compares a question with every vector of its coaching (no index). This measures that
scan on 50,000 random half-precision vectors of 768 numbers in a scratch table, which is the cost
that grows with the bank. It fails only above a generous limit: the numbers themselves are
written in the M11 demo notes. Set ``QBANK_SPEED_ROWS`` to measure another size by hand.
"""

import os
import time

from sqlalchemy import text

from qbank.core.db import Database

ROWS = int(os.environ.get("QBANK_SPEED_ROWS", "50000"))
LIMIT_SECONDS = 2.0  # generous: about 0.05 s was measured on a developer machine


def test_an_exact_search_over_a_large_bank_is_fast_enough(owner_db: Database) -> None:
    with owner_db.engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TEMP TABLE speed (id int PRIMARY KEY, embedding halfvec(768) NOT NULL)"
                " ON COMMIT DROP"
            )
        )
        conn.execute(
            text(
                "INSERT INTO speed SELECT g, (SELECT array_agg(random() - 0.5)"
                " FROM generate_series(1, 768) WHERE g > 0)::vector(768)::halfvec(768)"
                " FROM generate_series(1, :rows) g"
            ),
            {"rows": ROWS},
        )
        conn.execute(text("ANALYZE speed"))
        size = conn.execute(text("SELECT pg_total_relation_size('speed')")).scalar_one()
        timings = []
        for probe in (7, 8, 9):
            began = time.perf_counter()
            found = conn.execute(
                text(
                    "SELECT id FROM speed ORDER BY embedding <=>"
                    " (SELECT embedding FROM speed WHERE id = :probe), id LIMIT 10"
                ),
                {"probe": probe},
            ).all()
            timings.append(time.perf_counter() - began)
            assert len(found) == 10 and found[0].id == probe  # a vector is closest to itself
    print(f"T95: {ROWS} vectors, {size / 1_000_000:.0f} MB, searches {timings}")
    assert size < ROWS * 2_500  # about 1.6 KB a vector with the table's own overhead
    assert max(timings) < LIMIT_SECONDS
