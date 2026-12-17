"""Prerequisite links between concepts, rules kept by the database (M10 10a, C-07, ADR-0030).

Revision ID: 0056
Revises: 0055
Create Date: 2026-12-07

M10 design note §5. A link says "learn ``prerequisite`` before ``dependent``". The database keeps,
so no code path can break them:

- both concepts are this coaching's (composite foreign keys), never the same concept twice, one
  row per pair whatever its state (a rejected link stays, so the AI does not propose it again);
- both concepts are of the same discipline: their subject nodes have the same name (M10-D1), so
  Class 11 Physics may lead to Class 12 Physics but never to Mathematics;
- no loop among ``APPROVED`` links, and both concepts ``ACTIVE`` when a link becomes approved;
- at most 30 live links into one concept and 20,000 per coaching (product limits, my proposal).

The trigger takes a per-coaching lock first, so two admins approving "A before B" and "B before A"
at the same moment cannot both succeed. The service takes the same lock (same name), so it is
re-entered, not waited for. Links are never deleted: removing one marks it ``REJECTED``.
Coaching-owned, so FORCE row-level security with the tenant policy (ADR-0005).
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0056"
down_revision: str | None = "0055"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE concept_edges (
            id              uuid PRIMARY KEY,
            organization_id uuid NOT NULL REFERENCES organizations (id),
            prerequisite_id uuid NOT NULL,
            dependent_id    uuid NOT NULL,
            state           text NOT NULL DEFAULT 'PROPOSED'
                                CHECK (state IN ('PROPOSED', 'APPROVED', 'REJECTED')),
            source          text NOT NULL CHECK (source IN ('AI', 'PERSON')),
            reason          text NOT NULL DEFAULT '' CHECK (char_length(reason) <= 300),
            run_id          uuid,
            decided_by      uuid REFERENCES users (id),
            decided_at      timestamptz,
            revision        integer NOT NULL DEFAULT 1,
            created_at      timestamptz NOT NULL DEFAULT now(),
            updated_at      timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT concept_edges_not_itself CHECK (prerequisite_id <> dependent_id),
            -- Proposed means nobody has decided yet, and only the AI proposes.
            CONSTRAINT concept_edges_decided CHECK ((state = 'PROPOSED') = (decided_at IS NULL)),
            CONSTRAINT concept_edges_who_proposes CHECK (state <> 'PROPOSED' OR source = 'AI'),
            CONSTRAINT concept_edges_pair UNIQUE (organization_id, prerequisite_id, dependent_id),
            FOREIGN KEY (organization_id, prerequisite_id)
                REFERENCES concepts (organization_id, id),
            FOREIGN KEY (organization_id, dependent_id)
                REFERENCES concepts (organization_id, id)
        );
        -- Walking the graph in each direction, and the review list.
        CREATE INDEX concept_edges_by_dependent
            ON concept_edges (organization_id, dependent_id, state);
        CREATE INDEX concept_edges_by_prerequisite
            ON concept_edges (organization_id, prerequisite_id, state);
        CREATE INDEX concept_edges_by_state
            ON concept_edges (organization_id, state, created_at, id);

        ALTER TABLE concept_edges ENABLE ROW LEVEL SECURITY;
        ALTER TABLE concept_edges FORCE ROW LEVEL SECURITY;
        CREATE POLICY concept_edges_tenant ON concept_edges FOR ALL
            USING (organization_id = app_current_org())
            WITH CHECK (organization_id = app_current_org());

        CREATE FUNCTION concept_edges_guard() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
            disciplines integer;
            inactive integer;
            live_links integer;
        BEGIN
            -- The trigger runs before the table's own checks, so name this one here, not as a loop.
            IF NEW.prerequisite_id = NEW.dependent_id THEN
                RAISE EXCEPTION 'a concept cannot be its own prerequisite'
                    USING ERRCODE = '23514', CONSTRAINT = 'concept_edges_not_itself';
            END IF;
            -- Same discipline: the two concepts' subject nodes have the same name. (A concept that
            -- is not this coaching's is not seen here; the foreign keys refuse it right after.)
            SELECT count(DISTINCT n.name_key) INTO disciplines
              FROM concepts c
              JOIN taxonomy_nodes n
                ON n.organization_id = c.organization_id AND n.id = c.subject_id
             WHERE c.organization_id = NEW.organization_id
               AND c.id IN (NEW.prerequisite_id, NEW.dependent_id);
            IF disciplines > 1 THEN
                RAISE EXCEPTION 'concepts of different subjects cannot be linked'
                    USING ERRCODE = '23514', CONSTRAINT = 'concept_edges_same_discipline';
            END IF;

            IF TG_OP = 'INSERT' OR NEW.state IS DISTINCT FROM OLD.state
               OR NEW.prerequisite_id IS DISTINCT FROM OLD.prerequisite_id
               OR NEW.dependent_id IS DISTINCT FROM OLD.dependent_id THEN
                -- One writer at a time per coaching, from here to the end of the transaction.
                PERFORM pg_advisory_xact_lock(
                    hashtextextended('concept-links:' || NEW.organization_id::text, 0));

                IF NEW.state <> 'REJECTED' THEN
                    SELECT count(*) INTO live_links FROM concept_edges
                     WHERE organization_id = NEW.organization_id
                       AND dependent_id = NEW.dependent_id
                       AND state <> 'REJECTED' AND id <> NEW.id;
                    IF live_links >= 30 THEN
                        RAISE EXCEPTION 'a concept may have at most 30 prerequisites'
                            USING ERRCODE = '23514', CONSTRAINT = 'concept_edges_most_per_concept';
                    END IF;
                END IF;
                IF TG_OP = 'INSERT' THEN
                    SELECT count(*) INTO live_links FROM concept_edges
                     WHERE organization_id = NEW.organization_id;
                    IF live_links >= 20000 THEN
                        RAISE EXCEPTION 'a coaching may have at most 20000 concept links'
                            USING ERRCODE = '23514', CONSTRAINT = 'concept_edges_most_per_coaching';
                    END IF;
                END IF;

                IF NEW.state = 'APPROVED' THEN
                    SELECT count(*) INTO inactive FROM concepts
                     WHERE organization_id = NEW.organization_id
                       AND id IN (NEW.prerequisite_id, NEW.dependent_id)
                       AND state <> 'ACTIVE';
                    IF inactive > 0 THEN
                        RAISE EXCEPTION 'only active concepts can be linked'
                            USING ERRCODE = '23514', CONSTRAINT = 'concept_edges_active';
                    END IF;
                    -- A loop: the dependent already leads (by approved links) to the prerequisite.
                    IF EXISTS (
                        WITH RECURSIVE reach (id) AS (
                            SELECT NEW.dependent_id
                            UNION
                            SELECT e.dependent_id
                              FROM concept_edges e JOIN reach r ON e.prerequisite_id = r.id
                             WHERE e.organization_id = NEW.organization_id
                               AND e.state = 'APPROVED' AND e.id <> NEW.id
                        )
                        SELECT 1 FROM reach WHERE id = NEW.prerequisite_id
                    ) THEN
                        RAISE EXCEPTION 'this link would make a loop'
                            USING ERRCODE = '23514', CONSTRAINT = 'concept_edges_no_cycle';
                    END IF;
                END IF;
            END IF;
            RETURN NEW;
        END
        $$;

        CREATE TRIGGER concept_edges_guard BEFORE INSERT OR UPDATE ON concept_edges
            FOR EACH ROW EXECUTE FUNCTION concept_edges_guard();
    """)
    # Never deleted: removing a link marks it rejected.
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON concept_edges TO {APP_ROLE}")


def downgrade() -> None:
    op.execute("""
        DROP TRIGGER IF EXISTS concept_edges_guard ON concept_edges;
        DROP FUNCTION IF EXISTS concept_edges_guard();
        DROP TABLE IF EXISTS concept_edges;
    """)
