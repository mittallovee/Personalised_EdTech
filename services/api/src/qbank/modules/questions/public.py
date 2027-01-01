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
    PaperText,
    PublishedRef,
    paper_html,
    paper_texts,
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
    "PaperText",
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
    "paper_texts",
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


# Added after the list above, for M13 13e (copy to another coaching, A-08), M14 14j (flags in the
# bank, L-02), M14 14m (corrections made in the chat, M14-D11) and M16 16b (the past-year loader's
# dry run).
from qbank.modules.questions.chat_corrections import (
    CORRECTABLE_METADATA as CORRECTABLE_METADATA,
)
from qbank.modules.questions.chat_corrections import CORRECTABLE_PARTS as CORRECTABLE_PARTS
from qbank.modules.questions.chat_corrections import Correction as Correction
from qbank.modules.questions.chat_corrections import apply_correction as apply_correction
from qbank.modules.questions.chat_corrections import find_for_packet as find_for_packet
from qbank.modules.questions.chat_corrections import packet_item as packet_item
from qbank.modules.questions.copy import EVERYTHING as EVERYTHING
from qbank.modules.questions.copy import CopyScope as CopyScope
from qbank.modules.questions.copy import DraftRun as DraftRun
from qbank.modules.questions.copy import PublishedChunk as PublishedChunk
from qbank.modules.questions.copy import archive_batch as archive_batch
from qbank.modules.questions.copy import count_published as count_published
from qbank.modules.questions.copy import read_published as read_published
from qbank.modules.questions.copy import write_drafts as write_drafts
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
from qbank.modules.questions.service import content_findings as content_findings
