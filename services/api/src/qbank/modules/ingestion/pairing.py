"""Matching the questions of a paper to the lines of its answer key and solutions (M9 9g, G-07).

Two halves. ``match`` is pure: questions and key lines in, a verdict per question out, with no AI
call. ``rematch`` reads a group's latest readings from the database, runs ``match`` and records the
verdict **beside** each candidate. A key line is evidence, never an answer: nothing here writes
into a question's content (using the key's answer is a separate act of a person, 9h).

The verdicts (``Pairing``):

- ``MATCHED``: exactly one key line has this question's number (and section), and it does not
  disagree with an answer the page itself printed;
- ``CONFLICT``: the key disagrees with the answer the page itself printed (both are shown);
- ``AMBIGUOUS``: it is not known which line or which question is meant: the number is printed twice
  among the paper's questions, or the key has two lines for it that give different answers;
- ``NONE``: no number was printed, or the key has no line for it.

The number is the only join. A question number alone is never enough to join **files** (that is the
title's job, ``grouping.py``), but inside one group it is exactly what a key refers to.
"""

import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from qbank.core.ids import new_id
from qbank.modules.ingestion.extract.schema import answer_from_text
from qbank.modules.ingestion.models import (
    IngestCandidate,
    IngestCandidateEvent,
    IngestFile,
    IngestGroupFile,
    IngestKeyEntry,
    IngestRun,
)

PAIRINGS = ("NONE", "MATCHED", "CONFLICT", "AMBIGUOUS")
_QUESTION_WORD = re.compile(r"^(?:questions?|ques|qn|q)(?![a-z])\.?\s*", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class Q:
    """A question of the paper, as the page printed it."""

    id: UUID
    number: str | None
    section: str | None
    kind: str | None  # its question type
    printed_answer: dict[str, object] | None  # the answer the page itself printed, if any


@dataclass(frozen=True, slots=True)
class E:
    """One line of the key or solutions."""

    id: UUID
    number: str
    section: str | None
    answer_text: str | None
    solution_text: str | None


@dataclass(frozen=True, slots=True)
class Verdict:
    pairing: str
    entry_id: UUID | None
    note: str | None


def norm_number(value: str | None) -> str | None:
    """A printed number as a key: ``"Q.12"``, ``"12."``, ``"(12)"`` and ``"Question 12"`` all give
    ``"12"``; ``"12(a)"`` and ``"12a"`` give ``"12a"``. None when nothing is left."""
    if value is None:
        return None
    text = _QUESTION_WORD.sub("", value.strip())
    text = re.sub(r"[\s.()\[\]:\-]+", "", text).lower()
    return text or None


def norm_section(value: str | None) -> str | None:
    if value is None:
        return None
    words = re.split(r"[^\w]+", value.lower())
    joined = " ".join(w for w in words if w)
    return joined or None


def _text(entry: E) -> tuple[str | None, str | None]:
    answer = " ".join(entry.answer_text.split()).lower() if entry.answer_text else None
    solution = " ".join(entry.solution_text.split()).lower() if entry.solution_text else None
    return answer, solution


def key_agrees(question: Q, entry: E) -> bool | None:
    """Does the key's answer say what the page itself printed? None: they cannot be compared (the
    page printed no answer, the key gave none, or it could not be read as an answer for this kind
    of question)."""
    if question.printed_answer is None or question.kind is None or not entry.answer_text:
        return None
    from_key, _ = answer_from_text(question.kind, entry.answer_text, digits_are_options=True)
    if from_key is None:
        return None
    return from_key == question.printed_answer


def _answers_note(question: Q, entry: E) -> str:
    return (
        f"The page prints {_say(question.printed_answer)}, the key says "
        f"{entry.answer_text or 'nothing'}."
    )


def _say(answer: dict[str, object] | None) -> str:
    if not answer:
        return "no answer"
    for name in ("option_id", "value"):
        if name in answer:
            return str(answer[name])
    if "option_ids" in answer:
        return ", ".join(str(x) for x in answer["option_ids"])  # type: ignore[attr-defined]
    if answer.get("mode") == "range":
        return f"{answer.get('lower')} to {answer.get('upper')}"
    return "an answer"


def match(questions: Sequence[Q], entries: Sequence[E]) -> dict[UUID, Verdict]:
    """A verdict for every question of one paper."""
    by_number: dict[str, list[E]] = defaultdict(list)
    for entry in entries:
        number = norm_number(entry.number)
        if number is not None:
            by_number[number].append(entry)
    printed = Counter(
        (norm_number(q.number), norm_section(q.section)) for q in questions if q.number
    )
    out: dict[UUID, Verdict] = {}
    for question in questions:
        number = norm_number(question.number)
        if number is None:
            out[question.id] = Verdict(
                "NONE", None, "The page printed no number for this question."
            )
            continue
        section = norm_section(question.section)
        if printed[(number, section)] > 1:
            out[question.id] = Verdict(
                "AMBIGUOUS",
                None,
                f"Number {question.number} is printed more than once in this paper,"
                " so it is not known which question a key line belongs to.",
            )
            continue
        found = by_number.get(number, [])
        if section is not None:  # a section on both sides narrows the choice, never widens it
            same = [e for e in found if norm_section(e.section) == section]
            others = [e for e in found if norm_section(e.section) is None]
            found = same or others or found
        if not found:
            out[question.id] = Verdict(
                "NONE", None, f"The key has no line for number {question.number}."
            )
            continue
        distinct = {_text(e) for e in found}
        first = found[0]
        if len(distinct) > 1:
            out[question.id] = Verdict(
                "AMBIGUOUS",
                None,
                f"The key has {len(found)} lines for number {question.number} that do not agree,"
                " so it is not known which answer is meant.",
            )
            continue
        agrees = key_agrees(question, first)
        if agrees is False:
            out[question.id] = Verdict("CONFLICT", first.id, _answers_note(question, first))
            continue
        out[question.id] = Verdict("MATCHED", first.id, None)
    return out


# --- Reading and recording, for a group ---------------------------------------------------------


def latest_runs(session: Session, file_ids: Iterable[UUID]) -> dict[UUID, UUID]:
    """The newest finished reading of each file: older readings of the same file are not counted
    (a file read again must not make every number appear twice)."""
    ids = list(file_ids)
    if not ids:
        return {}
    rows = session.execute(
        select(IngestRun.file_id, IngestRun.id)
        .where(IngestRun.file_id.in_(ids), IngestRun.state.in_(("DONE", "PARTIAL")))
        .order_by(IngestRun.file_id, IngestRun.started_at.desc())
    ).all()
    latest: dict[UUID, UUID] = {}
    for file_id, run_id in rows:
        latest.setdefault(file_id, run_id)
    return latest


def _event(session: Session, candidate: IngestCandidate, verdict: Verdict) -> None:
    session.add(
        IngestCandidateEvent(
            id=new_id(),
            organization_id=candidate.organization_id,
            candidate_id=candidate.id,
            actor_user_id=None,
            action="PAIRING_CHANGED",
            detail={
                "pairing": verdict.pairing,
                "key_entry_id": str(verdict.entry_id) if verdict.entry_id else None,
                "note": verdict.note,
            },
        )
    )


def _record(
    session: Session, candidates: Sequence[IngestCandidate], verdicts: dict[UUID, Verdict]
) -> None:
    for candidate in candidates:
        if candidate.state != "NEW":
            continue  # a decided candidate keeps the pairing it had when it was decided
        verdict = verdicts.get(candidate.id, Verdict("NONE", None, None))
        if (candidate.pairing, candidate.key_entry_id, candidate.pairing_note) == (
            verdict.pairing,
            verdict.entry_id,
            verdict.note,
        ):
            continue
        session.execute(
            update(IngestCandidate)
            .where(IngestCandidate.id == candidate.id)
            .values(
                pairing=verdict.pairing,
                key_entry_id=verdict.entry_id,
                pairing_note=verdict.note,
            )
        )
        _event(session, candidate, verdict)


def rematch(session: Session, group_ids: Iterable[UUID], loose_files: Iterable[UUID] = ()) -> None:
    """Match again every paper of these groups (after a reading, a move or a role change), and clear
    the pairing of files that are now in no group. Only candidates a person has not decided yet are
    touched, and what a person edited is never touched at all."""
    for group_id in set(group_ids):
        file_ids = list(
            session.scalars(
                select(IngestGroupFile.file_id).where(IngestGroupFile.group_id == group_id)
            )
        )
        latest = latest_runs(session, file_ids)
        runs = list(latest.values())
        if not runs:
            continue
        candidates = list(
            session.scalars(
                select(IngestCandidate)
                .where(IngestCandidate.run_id.in_(runs))
                .order_by(IngestCandidate.file_id, IngestCandidate.page_no, IngestCandidate.ordinal)
            )
        )
        entries = list(
            session.scalars(
                select(IngestKeyEntry)
                .where(IngestKeyEntry.run_id.in_(runs))
                .order_by(IngestKeyEntry.file_id, IngestKeyEntry.page_no, IngestKeyEntry.ordinal)
            )
        )
        questions = [
            Q(
                c.id,
                c.printed_number,
                c.section,
                str(c.content.get("question_type")) if c.content.get("question_type") else None,
                c.content.get("answer") if isinstance(c.content.get("answer"), dict) else None,  # type: ignore[arg-type]
            )
            for c in candidates
        ]
        lines = [E(e.id, e.number, e.section, e.answer_text, e.solution_text) for e in entries]
        _record(session, candidates, match(questions, lines))
    for file_id in set(loose_files):
        run_ids = list(latest_runs(session, [file_id]).values())
        if not run_ids:
            continue
        stray = list(
            session.scalars(select(IngestCandidate).where(IngestCandidate.run_id.in_(run_ids)))
        )
        _record(session, stray, {})


def files_of(session: Session, group_id: UUID) -> list[IngestFile]:
    return list(
        session.scalars(
            select(IngestFile)
            .join(IngestGroupFile, IngestGroupFile.file_id == IngestFile.id)
            .where(IngestGroupFile.group_id == group_id)
        )
    )


# --- For the screens ----------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class KeyLine:
    """A key line with where it was read, as shown beside a candidate."""

    entry: IngestKeyEntry
    file_name: str
    uploaded_by: UUID  # who uploaded the file the line was read from (who may see it)


def keys_for(session: Session, candidates: Sequence[IngestCandidate]) -> dict[UUID, KeyLine]:
    """The key line each of these candidates was matched to (by candidate id)."""
    wanted = {c.key_entry_id for c in candidates if c.key_entry_id is not None}
    if not wanted:
        return {}
    rows = session.execute(
        select(IngestKeyEntry, IngestFile.file_name, IngestFile.uploaded_by)
        .join(IngestFile, IngestFile.id == IngestKeyEntry.file_id)
        .where(IngestKeyEntry.id.in_(wanted))
    ).all()
    found = {entry.id: KeyLine(entry, name, by) for entry, name, by in rows}
    return {c.id: found[c.key_entry_id] for c in candidates if c.key_entry_id in found}


@dataclass(frozen=True, slots=True)
class Summary:
    questions: int
    matched: int
    conflict: int
    ambiguous: int
    none: int
    unmatched_lines: list[KeyLine]


def summary(session: Session, file_ids: Sequence[UUID]) -> Summary:
    """How the pairing stands over these files (the ones a person may see): counts, and the key
    lines no question was matched to, so nothing in a key is lost from sight."""
    runs = list(latest_runs(session, file_ids).values())
    if not runs:
        return Summary(0, 0, 0, 0, 0, [])
    states = Counter(
        session.scalars(select(IngestCandidate.pairing).where(IngestCandidate.run_id.in_(runs)))
    )
    used = {
        key
        for key in session.scalars(
            select(IngestCandidate.key_entry_id).where(IngestCandidate.run_id.in_(runs))
        )
        if key is not None
    }
    rows = session.execute(
        select(IngestKeyEntry, IngestFile.file_name, IngestFile.uploaded_by)
        .join(IngestFile, IngestFile.id == IngestKeyEntry.file_id)
        .where(IngestKeyEntry.run_id.in_(runs), IngestKeyEntry.file_id.in_(list(file_ids)))
        .order_by(IngestKeyEntry.file_id, IngestKeyEntry.page_no, IngestKeyEntry.ordinal)
    ).all()
    loose = [KeyLine(entry, name, by) for entry, name, by in rows if entry.id not in used]
    return Summary(
        questions=sum(states.values()),
        matched=states["MATCHED"],
        conflict=states["CONFLICT"],
        ambiguous=states["AMBIGUOUS"],
        none=states["NONE"],
        unmatched_lines=loose[:100],
    )
