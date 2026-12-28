"""M14 14i. Draw, save and print a quick test (the first slice of J-01).

Only published questions, one per family; the same seed gives the same paper; a saved test keeps
the exact published version of every question, so a later edit never changes it.
"""

from dataclasses import dataclass
from math import ceil
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import NotFound, ValidationFailed
from qbank.core.permissions import Action, require
from qbank.core.storage import Storage
from qbank.modules.audit.public import record_event
from qbank.modules.organizations.public import get_organization
from qbank.modules.questions.public import (
    PaperItem,
    PaperSection,
    paper_html,
    printable,
    published_refs,
)
from qbank.modules.quicktests.models import QuickTest, QuickTestItem
from qbank.modules.quicktests.paper import Chosen, Recipe, check_picks, draw_paper
from qbank.modules.search.public import DrawSpec, draw_questions
from qbank.modules.taxonomy.public import names_of

MOST_QUESTIONS = 200
DEFAULT_MARKS = (4, -1)
MINUTES_A_QUESTION = 3


@dataclass(frozen=True, slots=True)
class Build:
    name: str
    spec: DrawSpec
    marks: dict[str, tuple[int, int]]  # type -> (right, wrong); the rest use the default
    total_minutes: int | None = None


@dataclass(frozen=True, slots=True)
class Pick:
    master_id: UUID
    version_id: UUID
    revision_id: UUID
    code: str
    question_type: str
    marks_correct: int
    marks_wrong: int


def _organization(principal: Principal) -> UUID:
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:
        raise NotFound("No such test.")
    return organization_id


def draw(session: Session, principal: Principal, build: Build) -> list[Pick]:
    """The paper this request gives. A short bank is said plainly, never quietly lowered."""
    require(principal, Action.CREATE_QUESTIONS)
    if sum(build.spec.per_type.values()) > MOST_QUESTIONS:
        raise ValidationFailed("Too many questions for one test.", code="TEST_TOO_LARGE")
    drawn = draw_questions(session, principal, build.spec)
    every = [d.master_id for found in drawn.picks.values() for d in found]
    refs = published_refs(session, principal, every)
    usable = printable(session, principal, [r.revision_id for r in refs.values()])
    picks: list[Pick] = []
    short: dict[str, int] = {}
    families: set[UUID] = set()  # across the types: a variant may be of another type
    for question_type, wanted in build.spec.per_type.items():
        right, wrong = build.marks.get(question_type, DEFAULT_MARKS)
        chosen: list[Pick] = []
        for d in drawn.picks.get(question_type, []):
            ref = refs.get(d.master_id)
            if len(chosen) == wanted or ref is None or ref.revision_id not in usable:
                continue
            if d.family_id not in families:
                families.add(d.family_id)
                chosen.append(
                    Pick(
                        d.master_id,
                        ref.version_id,
                        ref.revision_id,
                        d.code,
                        question_type,
                        right,
                        wrong,
                    )
                )
        picks += chosen
        if len(chosen) < wanted:
            short[question_type] = wanted - len(chosen)
    if short:
        raise ValidationFailed(
            "The bank does not have enough published questions for this test.",
            code="BANK_TOO_SMALL",
            details={"short": short},
        )
    return picks


def save(
    session: Session, principal: Principal, build: Build, *, request_id: str | None
) -> tuple[QuickTest, list[QuickTestItem]]:
    organization_id = _organization(principal)
    picks = draw(session, principal, build)
    minutes = build.total_minutes or ceil(len(picks) * MINUTES_A_QUESTION)
    test = QuickTest(
        organization_id=organization_id,
        name=build.name,
        seed=build.spec.seed,
        spec={
            "per_type": build.spec.per_type,
            "subject_ids": [str(i) for i in build.spec.subject_ids],
            "chapter_ids": [str(i) for i in build.spec.chapter_ids],
            "difficulty_min": build.spec.difficulty_min,
            "difficulty_max": build.spec.difficulty_max,
            "language": build.spec.language,
            "marks": {k: list(v) for k, v in build.marks.items()},
        },
        total_seconds=minutes * 60,
        created_by=principal.user_id,
    )
    session.add(test)
    session.flush()
    items = [
        QuickTestItem(
            organization_id=organization_id,
            test_id=test.id,
            position=n,
            master_id=p.master_id,
            code=p.code,
            version_id=p.version_id,
            revision_id=p.revision_id,
            question_type=p.question_type,
            marks_correct=p.marks_correct,
            marks_wrong=p.marks_wrong,
        )
        for n, p in enumerate(picks, 1)
    ]
    session.add_all(items)
    session.flush()
    record_event(
        session,
        action="QUICK_TEST_CREATED",
        entity_type="quick_test",
        entity_id=test.id,
        organization_id=organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before=None,
        after={"seed": test.seed, "questions": len(items)},
    )
    return test, items


def get(
    session: Session, principal: Principal, test_id: UUID
) -> tuple[QuickTest, list[QuickTestItem]]:
    require(principal, Action.CREATE_QUESTIONS)
    test = session.get(QuickTest, test_id)
    if test is None:
        raise NotFound("No such test.")
    items = list(
        session.scalars(
            select(QuickTestItem)
            .where(QuickTestItem.test_id == test_id)
            .order_by(QuickTestItem.position)
        )
    )
    return test, items


def list_tests(session: Session, principal: Principal) -> list[QuickTest]:
    require(principal, Action.CREATE_QUESTIONS)
    return list(session.scalars(select(QuickTest).order_by(QuickTest.created_at.desc()).limit(100)))


def print_page(
    session: Session,
    principal: Principal,
    storage: Storage,
    test_id: UUID,
    *,
    solutions: bool,
    solutions_only: bool = False,
) -> str:
    test, items = get(session, principal, test_id)
    sections, instructions, total_marks = _layout(session, test, items)
    organization = get_organization(session, test.organization_id)
    return paper_html(
        session,
        storage,
        principal,
        name=test.name,
        total_minutes=ceil(test.total_seconds / 60),
        items=[PaperItem(i.revision_id, i.marks_correct, i.marks_wrong) for i in items],
        solutions=solutions,
        sections=sections,
        coaching=organization.display_name if organization else None,
        instructions=instructions,
        only_solutions=solutions_only,
        total_marks=total_marks,
    )


TYPE_LABELS = {
    "SCQ": "Single correct",
    "MULTI_CORRECT": "One or more correct",
    "INTEGER": "Integer answer",
    "SINGLE_DIGIT": "Single digit answer",
    "NUMERICAL": "Numerical answer",
    "MATCHING": "Matching",
    "ASSERTION_REASON": "Assertion and reason",
    "MULTIPLE_STATEMENT": "Statements",
}


MINUS = "\u2212"  # the minus sign, as printed papers show it


def _marks(right: int, wrong: int) -> str:
    lost = f"{MINUS}{abs(wrong)}" if wrong else "0"
    return f"+{right} for a right answer, {lost} for a wrong one"


def _layout(
    session: Session, test: QuickTest, items: list[QuickTestItem]
) -> tuple[list[PaperSection], list[str], int | None]:
    """M15 15d. A pattern paper's subject and section headings, its marking instructions and its
    maximum marks, from the saved layout. A quick test (M14) has none of these."""
    spec = test.spec or {}
    layout = spec.get("layout")
    recipe = spec.get("recipe") or {}
    if spec.get("kind") != "PATTERN" or not isinstance(layout, list) or len(layout) != len(items):
        return [], [], None
    groups = recipe.get("groups") or []
    rows = recipe.get("rows") or []
    total = 0
    first_subjects = [UUID(g["subject_ids"][0]) for g in groups if g.get("subject_ids")]
    names = names_of(session, first_subjects)
    sections: list[PaperSection] = []
    lines: list[str] = []
    last: tuple[int, int] | None = None
    for index, (group, row) in enumerate(layout):
        if last is None or group != last[0]:
            subject = first_subjects[group] if group < len(first_subjects) else None
            sections.append(
                PaperSection(index, names.get(subject, "Subject") if subject else "Subject")
            )
        if last is None or (group, row) != last:
            count = sum(1 for g, r in layout if (g, r) == (group, row))
            item = items[index]
            label = TYPE_LABELS.get(item.question_type, item.question_type.title())
            marks = _marks(item.marks_correct, item.marks_wrong)
            attempt = rows[row].get("attempt") if row < len(rows) else None
            answered = min(attempt or count, count)
            total += answered * item.marks_correct
            note = f"{count} question{'s' if count != 1 else ''}; {marks}."
            line = f"Section {row + 1}, {label}: {marks}, 0 if left blank."
            if answered < count:  # JEE Main and NEET 2021-24: a choice of questions
                note = f"Answer any {answered} of these {count} questions; {marks}."
                line = (
                    f"Section {row + 1}, {label}: answer any {answered} of its {count} "
                    f"questions; {marks}, 0 if left blank."
                )
            sections.append(PaperSection(index, f"Section {row + 1}: {label}", note, level=3))
            if line not in lines:
                lines.append(line)
        last = (group, row)
    subjects = len({g for g, _ in layout})
    lines.insert(
        0,
        f"The paper has {len(items)} questions in {subjects} subject"
        f"{'s' if subjects != 1 else ''}, numbered in one series.",
    )
    return sections, lines, total


def save_pattern(
    session: Session,
    principal: Principal,
    name: str,
    recipe: Recipe,
    *,
    total_minutes: int | None,
    request_id: str | None,
    chosen: list[Chosen] | None = None,
) -> tuple[QuickTest, list[QuickTestItem]]:
    """M15 15a, 15c. Save the paper the person previewed (``chosen``, checked again), or with no
    ``chosen`` draw it now; a draw with anything short is refused (never filled quietly)."""
    organization_id = _organization(principal)
    if chosen is not None:
        picks = check_picks(session, principal, recipe, chosen)
    else:
        drawn = draw_paper(session, principal, recipe)
        if drawn.shortages:
            raise ValidationFailed(
                "The bank does not have enough published questions for this test.",
                code="BANK_TOO_SMALL",
                details={"shortages": len(drawn.shortages)},
            )
        picks = drawn.picks
    minutes = total_minutes or ceil(len(picks) * MINUTES_A_QUESTION)
    test = QuickTest(
        organization_id=organization_id,
        name=name,
        seed=recipe.seed,
        spec={
            "kind": "PATTERN",
            "recipe": recipe_json(recipe),
            # Each position's subject group and pattern row, for the printed sections (15d).
            "layout": [[p.group, p.row] for p in picks],
        },
        total_seconds=minutes * 60,
        created_by=principal.user_id,
    )
    session.add(test)
    session.flush()
    items = [
        QuickTestItem(
            organization_id=organization_id,
            test_id=test.id,
            position=n,
            master_id=p.master_id,
            code=p.code,
            version_id=p.version_id,
            revision_id=p.revision_id,
            question_type=p.question_type,
            marks_correct=p.marks_correct,
            marks_wrong=p.marks_wrong,
        )
        for n, p in enumerate(picks, 1)
    ]
    session.add_all(items)
    session.flush()
    record_event(
        session,
        action="QUICK_TEST_CREATED",
        entity_type="quick_test",
        entity_id=test.id,
        organization_id=organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before=None,
        after={
            "seed": test.seed,
            "questions": len(items),
            "kind": "PATTERN",
            "previewed": chosen is not None,
        },
    )
    return test, items


def recipe_json(recipe: Recipe) -> dict[str, object]:
    """The recipe as saved with the test, so the same paper can be drawn again."""
    return {
        "rows": [
            {
                "question_type": r.question_type,
                "count": r.count,
                "marks_correct": r.marks_correct,
                "marks_wrong": r.marks_wrong,
                "attempt": r.attempt,
            }
            for r in recipe.rows
        ],
        "groups": [
            {
                "subject_ids": [str(i) for i in g.subject_ids],
                "chapter_ids": [str(i) for i in g.chapter_ids],
                "fixed": {str(k): v for k, v in g.fixed.items()},
            }
            for g in recipe.groups
        ],
        "mix": list(recipe.mix) if recipe.mix else None,
        "sources": list(recipe.sources),
        "leave_out_used": recipe.leave_out_used,
        "other_chapters": recipe.other_chapters,
        "near_difficulty": recipe.near_difficulty,
        "language": recipe.language,
    }
