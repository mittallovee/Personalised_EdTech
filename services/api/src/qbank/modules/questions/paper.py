"""M14 14i. A paper to print: questions without answers, then the answer key, optionally solutions.

Built from the frozen revisions a test points at, so a later edit never changes a saved paper. It
uses the same escaping and equation conversion as the export (no script, text always escaped).
"""

from collections.abc import Callable
from dataclasses import dataclass
from html import escape
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import NotFound
from qbank.core.latexmathml import UnsupportedLatex
from qbank.core.permissions import Action, require
from qbank.core.storage import Storage
from qbank.modules.assets.public import CleanImage, existing_image_ids, read_picture
from qbank.modules.questions.export_html import (
    PictureLoader,
    _entries,
    answer_text,
    blocks_html,
)
from qbank.modules.questions.image_checks import image_ids
from qbank.modules.questions.models import PublishedVersion, QuestionMaster, QuestionRevision
from qbank.modules.questions.passage_lookup import checkpoint_bodies, pinned_passage


@dataclass(frozen=True, slots=True)
class PublishedRef:
    version_id: UUID
    revision_id: UUID


@dataclass(frozen=True, slots=True)
class PaperText:
    master_id: UUID
    code: str
    content: dict[str, Any]
    passage: list[dict[str, Any]] | None


@dataclass(frozen=True, slots=True)
class PaperItem:
    revision_id: UUID
    marks_correct: int
    marks_wrong: int


def published_refs(
    session: Session, principal: Principal, master_ids: list[UUID]
) -> dict[UUID, PublishedRef]:
    """The version and frozen revision each question is published as right now."""
    require(principal, Action.CREATE_QUESTIONS)
    rows = session.execute(
        select(QuestionMaster.id, PublishedVersion.version_id, PublishedVersion.revision_id)
        .join(PublishedVersion, PublishedVersion.version_id == QuestionMaster.published_version_id)
        .where(QuestionMaster.id.in_(master_ids), QuestionMaster.archived_at.is_(None))
    ).all()
    return {row[0]: PublishedRef(row[1], row[2]) for row in rows}


# What a screen needs to show a question: no solution, no labels, nothing about its history.
_SHOWN = (
    "question_type",
    "stem",
    "options",
    "statements",
    "left",
    "right",
    "assertion",
    "reason",
    "answer",
)


def paper_texts(session: Session, principal: Principal, master_ids: list[UUID]) -> list[PaperText]:
    """J-01. What a paper would print of these questions, in the order asked: the published,
    frozen revision and its passage checkpoint (D-14). Anything not published is left out."""
    require(principal, Action.CREATE_QUESTIONS)
    refs = published_refs(session, principal, master_ids)
    rows = session.execute(
        select(QuestionMaster.id, QuestionMaster.code).where(QuestionMaster.id.in_(list(refs)))
    ).all()
    codes = {row[0]: row[1] for row in rows}
    found: list[tuple[UUID, dict[str, Any]]] = []
    for master_id in master_ids:
        ref = refs.get(master_id)
        revision = session.get(QuestionRevision, ref.revision_id) if ref else None
        if revision is not None:
            found.append((master_id, revision.content))
    pins = {master_id: pinned_passage(content) for master_id, content in found}
    bodies = checkpoint_bodies(session, {pin for pin in pins.values() if pin})
    return [
        PaperText(
            master_id=master_id,
            code=codes[master_id],
            content={k: content[k] for k in _SHOWN if k in content},
            passage=bodies.get(pin) if (pin := pins[master_id]) else None,
        )
        for master_id, content in found
    ]


def printable(session: Session, principal: Principal, revision_ids: list[UUID]) -> set[UUID]:
    """The revisions whose paper text can be written (an equation can be one we cannot convert)."""
    require(principal, Action.CREATE_QUESTIONS)
    usable: set[UUID] = set()

    def no_picture(_: UUID) -> tuple[str, bytes]:
        return "image/png", b""

    for revision_id in revision_ids:
        revision = session.get(QuestionRevision, revision_id)
        if revision is None:
            continue
        try:
            _question(1, revision.content, PaperItem(revision_id, 0, 0), no_picture)
            answer_text(revision.content.get("answer"))
            blocks_html(revision.content.get("solution"), no_picture)
            pin = pinned_passage(revision.content)
            if pin is not None:
                bodies = checkpoint_bodies(session, [pin])
                if pin not in bodies:
                    continue
                # A passage can be frozen naming a picture the coaching does not have.
                pictures = image_ids(bodies[pin])
                if existing_image_ids(session, pictures) != pictures:
                    continue
                blocks_html(bodies[pin], no_picture)
        except UnsupportedLatex:
            continue
        usable.add(revision_id)
    return usable


Box = tuple[int, int]  # the most width and height a picture may take, in CSS pixels
WIDE: Box = (520, 260)  # in a question's own text or a solution
NARROW: Box = (320, 140)  # in an option, a statement or a matching entry


def display_size(width: int, height: int, box: Box) -> tuple[int, int]:
    """How large to print a picture. Scanned figures are far bigger than the text around them, so a
    large one is shown at half size (never under 240 wide on that account), then fitted to its box.
    """
    target = min(width, max(width / 2, 240))
    scale = min(target / width, box[0] / width, box[1] / height)
    return max(1, round(width * scale)), max(1, round(height * scale))


def _question(
    number: int,
    content: dict[str, Any],
    marks: PaperItem,
    picture: PictureLoader,
    fit: Callable[[UUID, Box], tuple[int, int]] | None = None,
    passage: str = "",
) -> str:
    wide = None if fit is None else lambda asset_id: fit(asset_id, WIDE)
    narrow = None if fit is None else lambda asset_id: fit(asset_id, NARROW)
    parts = [
        f'<section class="q"><h2>Q{number}. '
        f'<span class="m">(+{marks.marks_correct}, &minus;{abs(marks.marks_wrong)})</span></h2>',
        passage,
        blocks_html(content.get("stem"), picture, wide),
    ]
    for field, heading in (("assertion", "Assertion"), ("reason", "Reason")):
        if content.get(field):
            parts.append(f"<p><b>{heading}</b></p>{blocks_html(content[field], picture, wide)}")
    for field, heading in (
        ("statements", ""),
        ("left", "List I"),
        ("right", "List II"),
        ("options", ""),
    ):
        if heading and content.get(field):
            parts.append(f"<p><b>{heading}</b></p>")
        parts.append(_entries(content, field, picture, narrow))
    parts.append("</section>")
    return "".join(parts)


_STYLE = (
    "html{color-scheme:light}"
    "body{font-family:sans-serif;max-width:48rem;margin:1.5rem auto;line-height:1.4;"
    "background:#fff;color:#000}"
    ".q{break-inside:avoid;margin:1rem 0}h2{font-size:1rem}.m{font-weight:normal;color:#444}"
    ".q>div{display:flex;gap:.6rem;align-items:baseline}.q>div p{margin:.25rem 0}"
    ".q>div:has(img){align-items:flex-start}"  # the label beside the top of its picture
    "img{max-width:100%;height:auto}table{border-collapse:collapse}td{padding:.2rem .5rem}"
    ".sec,.sec+p{break-after:avoid}"  # a heading is never left alone at the foot of a page
    "[mathvariant=bold]{font-weight:bold}"  # browsers ignore the MathML attribute itself
    ".org{font-weight:bold;text-align:center;margin:0}.sec{border-bottom:1px solid #000;"
    "margin-top:1.5rem}h3.sec{border-bottom:none}.ins ol{padding-left:1.2rem}"
    "@media print{.key{break-before:page}}"
)


@dataclass(frozen=True, slots=True)
class PaperSection:
    """M15 15d. A heading printed before the question at index ``first`` (0-based)."""

    first: int
    title: str
    note: str = ""
    level: int = 2  # 2: a subject; 3: a section inside it


def paper_html(
    session: Session,
    storage: Storage,
    principal: Principal,
    *,
    name: str,
    total_minutes: int,
    items: list[PaperItem],
    solutions: bool,
    sections: list[PaperSection] | None = None,
    coaching: str | None = None,
    instructions: list[str] | None = None,
    only_solutions: bool = False,
    total_marks: int | None = None,
) -> str:
    """The paper, then the answer key (and the solutions when asked), as one page to print.
    ``only_solutions`` gives the solutions booklet instead. Every text is escaped."""
    require(principal, Action.CREATE_QUESTIONS)

    loaded: dict[UUID, CleanImage] = {}

    def load(asset_id: UUID) -> CleanImage:
        if asset_id not in loaded:
            loaded[asset_id] = read_picture(session, storage, asset_id)
        return loaded[asset_id]

    def picture(asset_id: UUID) -> tuple[str, bytes]:
        found = load(asset_id)
        return found.content_type, found.data

    def fit(asset_id: UUID, box: Box) -> tuple[int, int]:
        found = load(asset_id)
        return display_size(found.width, found.height, box)

    def solution(content: dict[str, Any]) -> str:
        return blocks_html(content.get("solution"), picture, lambda asset_id: fit(asset_id, WIDE))

    contents: list[dict[str, Any]] = []
    for item in items:
        revision = session.get(QuestionRevision, item.revision_id)
        if revision is None:
            raise NotFound("A question of this test is no longer there.")
        contents.append(revision.content)
    # Less than the sum of the questions' marks when a section gives a choice of questions.
    total = sum(i.marks_correct for i in items) if total_marks is None else total_marks
    head = (
        (f'<p class="org">{escape(coaching)}</p>' if coaching else "")
        + f"<h1>{escape(name)}</h1><p>{len(items)} questions &middot; {total} marks &middot; "
        f"{total_minutes} minutes</p>"
    )
    if instructions:
        head += (
            '<section class="ins"><h2>Instructions</h2><ol>'
            + "".join(f"<li>{escape(line)}</li>" for line in instructions)
            + "</ol></section>"
        )
    before: dict[int, str] = {}
    for section in sections or []:
        tag = "h2" if section.level == 2 else "h3"
        note = f'<p class="m">{escape(section.note)}</p>' if section.note else ""
        before[section.first] = (
            before.get(section.first, "")
            + f'<{tag} class="sec">{escape(section.title)}</{tag}>{note}'
        )
    pins = [pinned_passage(c) for c in contents]
    bodies = checkpoint_bodies(session, {pin for pin in pins if pin})

    def passage(index: int) -> str:
        """The passage above the first question that needs it; a note above the ones after."""
        pin = pins[index]
        if pin is None or only_solutions:
            return ""
        if index and pins[index - 1] == pin:
            return '<p class="m">Same passage as the question above.</p>'
        if pin not in bodies:
            raise NotFound("A passage of this test is no longer there.")
        try:
            text = blocks_html(bodies[pin], picture, lambda asset_id: fit(asset_id, WIDE))
        except UnsupportedLatex, NotFound:
            # A test saved before passages were printed: say so, do not refuse the whole paper.
            text = '<p class="m">This passage could not be printed. Make the paper again.</p>'
        return f"<p><b>Passage</b></p>{text}"

    paper = [
        before.get(n - 1, "") + _question(n, c, i, picture, fit, passage(n - 1))
        for n, (c, i) in enumerate(zip(contents, items, strict=True), 1)
    ]
    key = "".join(
        f"<tr><td>{n}</td><td>{escape(answer_text(c.get('answer')))}</td></tr>"
        for n, c in enumerate(contents, 1)
    )
    tail = f'<section class="key"><h1>Answer key</h1><table border="1">{key}</table></section>'

    def booklet() -> str:
        """Every question's solution, or that there is none yet: the numbers never skip."""
        return "".join(
            f'<section class="q"><h2>Solution {n}</h2>{solution(c)}</section>'
            if c.get("solution")
            else f'<section class="q"><h2>Solution {n}</h2><p class="m">No solution yet.</p>'
            "</section>"
            for n, c in enumerate(contents, 1)
        )

    if only_solutions:
        title = f"{escape(name)}: solutions"
        org = f'<p class="org">{escape(coaching)}</p>' if coaching else ""
        return (
            '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f"<title>{title}</title><style>{_STYLE}</style></head><body>"
            f"{org}<h1>{title}</h1>{booklet()}</body></html>\n"
        )
    if solutions:
        tail += booklet()
    return (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        f"<title>{escape(name)}</title><style>{_STYLE}</style></head><body>"
        + head
        + "".join(paper)
        + tail
        + "</body></html>\n"
    )
