"""Merging a concept into another by redirect (M10 10c, C-09, ADR-0030).

Revision ID: 0057
Revises: 0056
Create Date: 2026-12-07

M10 design note §8. A merged concept keeps its row and id, so nothing that stored its id breaks;
it is only marked ``MERGED`` and points at the concept it was merged into:

- ``merged_into_id`` is set exactly when the state is ``MERGED``, never to itself;
- the target is in the same subject node (a composite foreign key on the subject), and when the
  pointer is written the target is ``ACTIVE`` and not itself merged (a trigger). The service keeps
  the redirect one step deep by pointing everything that pointed at a concept at its new target.

A link whose end is retired later keeps being movable: moving a link to the concept it was merged
into is not "approving" it, so the active check of the link rules now applies when a link is
added or its state changes, not when an end is replaced.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0057"
down_revision: str | None = "0056"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

GUARD = """
CREATE OR REPLACE FUNCTION concept_edges_guard() RETURNS trigger LANGUAGE plpgsql AS $$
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
            -- Both concepts must be active when a link is added or becomes approved; replacing
            -- an end (a merge moving the link) does not ask a retired neighbour to be active.
            IF TG_OP = 'INSERT' OR OLD.state IS DISTINCT FROM NEW.state THEN
                SELECT count(*) INTO inactive FROM concepts
                 WHERE organization_id = NEW.organization_id
                   AND id IN (NEW.prerequisite_id, NEW.dependent_id)
                   AND state <> 'ACTIVE';
                IF inactive > 0 THEN
                    RAISE EXCEPTION 'only active concepts can be linked'
                        USING ERRCODE = '23514', CONSTRAINT = 'concept_edges_active';
                END IF;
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
"""


def upgrade() -> None:
    op.execute("""
        ALTER TABLE concepts ADD COLUMN IF NOT EXISTS merged_into_id uuid;
        -- squawk-ignore ban-drop-constraint -- widened below; makes the statement safe to repeat
        ALTER TABLE concepts DROP CONSTRAINT IF EXISTS concepts_state_check;
        ALTER TABLE concepts ADD CONSTRAINT concepts_state_check
            CHECK (state IN ('ACTIVE', 'DEPRECATED', 'MERGED')) NOT VALID;
        -- squawk-ignore ban-drop-constraint -- not there yet: only so that a rerun works
        ALTER TABLE concepts DROP CONSTRAINT IF EXISTS concepts_merged_target;
        ALTER TABLE concepts ADD CONSTRAINT concepts_merged_target
            CHECK ((state = 'MERGED') = (merged_into_id IS NOT NULL)
                   AND merged_into_id IS DISTINCT FROM id) NOT VALID;
        -- squawk-ignore ban-drop-constraint -- not there yet: only so that a rerun works
        ALTER TABLE concepts DROP CONSTRAINT IF EXISTS concepts_merged_into_fk;
        -- The target is in the same coaching and the same subject node.
        ALTER TABLE concepts ADD CONSTRAINT concepts_merged_into_fk
            FOREIGN KEY (organization_id, merged_into_id, subject_id)
            REFERENCES concepts (organization_id, id, subject_id) NOT VALID;
    """)
    with op.get_context().autocommit_block():
        op.execute("ALTER TABLE concepts VALIDATE CONSTRAINT concepts_state_check")
        op.execute("ALTER TABLE concepts VALIDATE CONSTRAINT concepts_merged_target")
        op.execute("ALTER TABLE concepts VALIDATE CONSTRAINT concepts_merged_into_fk")
        # What was merged into a concept: the reads that widen "X" to "X and its merged".
        op.execute(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS concepts_by_merged_into"
            " ON concepts (organization_id, merged_into_id) WHERE merged_into_id IS NOT NULL"
        )
    op.execute("""
        CREATE OR REPLACE FUNCTION concepts_merge_guard() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
            target_state text;
            target_next uuid;
        BEGIN
            IF NEW.merged_into_id IS NULL
               OR (TG_OP = 'UPDATE' AND NEW.merged_into_id IS NOT DISTINCT FROM OLD.merged_into_id)
            THEN
                RETURN NEW;
            END IF;
            SELECT state, merged_into_id INTO target_state, target_next FROM concepts
             WHERE organization_id = NEW.organization_id AND id = NEW.merged_into_id;
            IF target_state IS DISTINCT FROM 'ACTIVE' OR target_next IS NOT NULL THEN
                RAISE EXCEPTION 'a concept can only be merged into an active concept'
                    USING ERRCODE = '23514', CONSTRAINT = 'concepts_merge_target_active';
            END IF;
            RETURN NEW;
        END
        $$;
        DROP TRIGGER IF EXISTS concepts_merge_guard ON concepts;
        CREATE TRIGGER concepts_merge_guard BEFORE INSERT OR UPDATE ON concepts
            FOR EACH ROW EXECUTE FUNCTION concepts_merge_guard();
    """)
    op.execute(GUARD)


def downgrade() -> None:
    # Back to the rules of 0056: a merged concept becomes a retired one again.
    op.execute("""
        DROP TRIGGER IF EXISTS concepts_merge_guard ON concepts;
        DROP FUNCTION IF EXISTS concepts_merge_guard();
        UPDATE concepts SET state = 'DEPRECATED', merged_into_id = NULL WHERE state = 'MERGED';
        -- squawk-ignore ban-drop-constraint -- undoing this migration
        ALTER TABLE concepts DROP CONSTRAINT IF EXISTS concepts_merged_into_fk;
        -- squawk-ignore ban-drop-constraint -- undoing this migration
        ALTER TABLE concepts DROP CONSTRAINT IF EXISTS concepts_merged_target;
        -- squawk-ignore ban-drop-constraint -- undoing this migration
        ALTER TABLE concepts DROP CONSTRAINT IF EXISTS concepts_state_check;
        ALTER TABLE concepts ADD CONSTRAINT concepts_state_check
            CHECK (state IN ('ACTIVE', 'DEPRECATED'));
        DROP INDEX IF EXISTS concepts_by_merged_into;
        -- squawk-ignore ban-drop-column -- undoing this migration
        ALTER TABLE concepts DROP COLUMN IF EXISTS merged_into_id;
    """)
