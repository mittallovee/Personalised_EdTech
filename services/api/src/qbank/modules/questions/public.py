"""Public interface of the questions module. Other modules import only from here."""

from qbank.modules.questions.ai_access import (
    Applied,
    CreatedQuestion,
    QuestionForAi,
    apply_changes,
    apply_labels,
    create_question_from_content,
    create_translation,
    create_variant,
    duplicates_of_content,
    read_for_ai,
)
from qbank.modules.questions.bank_sync import reindex_bank
from qbank.modules.questions.domain.workflow import State
from qbank.modules.questions.duplicate_key import duplicate_key
from qbank.modules.questions.extras import (
    UNKNOWN_SOURCE,
    list_extras,
    masters_from_sources,
    put_extra,
    source_counts,
)
from qbank.modules.questions.extras_registry import check_key, check_value
from qbank.modules.questions.findings import Finding, Level
from qbank.modules.questions.paper import (
    PaperItem,
    PaperSection,
    PublishedRef,
    paper_html,
    printable,
    published_refs,
)
from qbank.modules.questions.passage_content import validate_passage
from qbank.modules.questions.passage_service import checkpoint as checkpoint_passage
from qbank.modules.questions.passage_service import create_passage, get_passage
from qbank.modules.questions.passage_service import save_working_revision as save_passage
from qbank.modules.questions.queue import (
    QueueCounts,
    QueueFilters,
    QueueRow,
    list_queue,
    queue_counts,
)
from qbank.modules.questions.quick_publish import publish_ready_draft
from qbank.modules.questions.routing import Reviewer, list_reviewers, my_subjects, set_subjects
from qbank.modules.questions.rules import DEFAULT_RULES, Rules
from qbank.modules.questions.service import check_storable, create_question
from qbank.modules.questions.text_correction import ids_by_code, replace_untouched_text
from qbank.modules.questions.translation import structure_matches
from qbank.modules.questions.validate import QUESTION_TYPES, validate_content
from qbank.modules.search.public import DuplicateCandidate

__all__ = [
    "DEFAULT_RULES",
    "QUESTION_TYPES",
    "UNKNOWN_SOURCE",
    "Applied",
    "CreatedQuestion",
    "DuplicateCandidate",
    "Finding",
    "Level",
    "PaperItem",
    "PaperSection",
    "PublishedRef",
    "QuestionForAi",
    "QueueCounts",
    "QueueFilters",
    "QueueRow",
    "Reviewer",
    "Rules",
    "State",
    "apply_changes",
    "apply_labels",
    "check_key",
    "check_storable",
    "check_value",
    "checkpoint_passage",
    "create_passage",
    "create_question",
    "create_question_from_content",
    "create_translation",
    "create_variant",
    "duplicate_key",
    "duplicates_of_content",
    "get_passage",
    "ids_by_code",
    "list_extras",
    "list_queue",
    "list_reviewers",
    "masters_from_sources",
    "my_subjects",
    "paper_html",
    "printable",
    "publish_ready_draft",
    "published_refs",
    "put_extra",
    "queue_counts",
    "read_for_ai",
    "reindex_bank",
    "replace_untouched_text",
    "save_passage",
    "set_subjects",
    "source_counts",
    "structure_matches",
    "validate_content",
    "validate_passage",
]


# M13 13e (A-08, ADR-0034): the questions part of a one-time copy to another coaching.
from qbank.modules.questions.copy import EVERYTHING as EVERYTHING
from qbank.modules.questions.copy import CopyScope as CopyScope
from qbank.modules.questions.copy import DraftRun as DraftRun
from qbank.modules.questions.copy import PublishedChunk as PublishedChunk
from qbank.modules.questions.copy import archive_batch as archive_batch
from qbank.modules.questions.copy import count_published as count_published
from qbank.modules.questions.copy import read_published as read_published
from qbank.modules.questions.copy import write_drafts as write_drafts

# M14 14j (L-02): flags and extras in the bank's own list.
from qbank.modules.questions.extras_filter import ExtraFilter as ExtraFilter
from qbank.modules.questions.extras_filter import (
    extras_conditions as extras_conditions,
)
from qbank.modules.questions.extras_filter import (
    parse_extras_filter as parse_extras_filter,
)
from qbank.modules.questions.extras_flags import FlagMark as FlagMark
from qbank.modules.questions.extras_flags import flag_counts as flag_counts
from qbank.modules.questions.extras_flags import flag_marks as flag_marks
