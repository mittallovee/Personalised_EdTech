"""Template numericals (Q-08): write a question once with value ranges and an answer formula, then
make versions of it with the answers worked out.

The template is an ordinary draft whose text holds ``[[name]]`` placeholders; this keeps beside it
the ranges and the formula. Each version is a new draft of the person who made it, with no
placeholders left, and goes through review like any other question.
"""

import random
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from qbank.core import formula
from qbank.core.auth import Principal
from qbank.core.errors import Conflict, NotFound, ValidationFailed
from qbank.core.permissions import Action, may_access_draft, require
from qbank.modules.audit.public import record_event
from qbank.modules.questions import service
from qbank.modules.questions.findings import Level
from qbank.modules.questions.models import QuestionTemplate
from qbank.modules.questions.placeholders import fill, placeholders
from qbank.modules.questions.validate import validate_content

ANSWER = "answer"  # [[answer]] may be used in the solution
MOST_VARIABLES = 6
MOST_VERSIONS = 50
MOST_STEPS = 10_000
_NUMERIC_TYPES = ("NUMERICAL", "INTEGER", "SINGLE_DIGIT")


@dataclass(frozen=True, slots=True)
class Variable:
    name: str
    minimum: str
    maximum: str
    step: str


@dataclass(frozen=True, slots=True)
class Version:
    values: dict[str, str]
    answer: str
    content: dict[str, Any]


def _refuse(message: str) -> ValidationFailed:
    return ValidationFailed(message, code="TEMPLATE_INVALID")


def _range(variable: Variable) -> tuple[Decimal, Decimal, int]:
    """The first value, the step and how many values there are."""
    try:
        low, high, step = (
            Decimal(variable.minimum),
            Decimal(variable.maximum),
            Decimal(variable.step),
        )
    except InvalidOperation:
        raise _refuse(f"'{variable.name}' needs numbers for its range and step.") from None
    if not (low.is_finite() and high.is_finite() and step.is_finite()) or step <= 0 or high < low:
        raise _refuse(f"'{variable.name}' needs a step above zero and a maximum not below it.")
    if max(abs(low), abs(high), step) > Decimal("1e9") or step < Decimal("1e-6"):
        raise _refuse(f"'{variable.name}' is out of range.")
    count = int((high - low) / step) + 1
    if count > MOST_STEPS:
        raise _refuse(f"'{variable.name}' has more than {MOST_STEPS} values: use a larger step.")
    return low, step, count


def check(content: dict[str, Any], variables: list[Variable], expression: str) -> None:
    """Refuse a template that could not make versions, saying what to fix."""
    if content.get("question_type") not in _NUMERIC_TYPES:
        raise _refuse("Only a numerical or integer question can be a template.")
    names = [v.name for v in variables]
    if len(set(names)) != len(names) or {*names} & (formula.RESERVED | {ANSWER}):
        raise _refuse("Each value needs its own name that is not a function, pi or answer.")
    for variable in variables:
        _range(variable)
    used = placeholders({k: v for k, v in content.items() if k != "metadata"})
    unknown = used - {*names, ANSWER}
    if unknown:
        raise _refuse("The text uses [[" + "]], [[".join(sorted(unknown)) + "]] with no range.")
    if not used:
        raise _refuse("The text has no [[name]] placeholder, so every version would be the same.")
    try:
        formula.evaluate(formula.parse(expression), {v.name: _range(v)[0] for v in variables})
    except formula.FormulaError as error:
        raise _refuse(f"Answer formula: {error}") from None


def make_versions(
    content: dict[str, Any],
    variables: list[Variable],
    expression: str,
    *,
    count: int,
    seed: int,
) -> list[Version]:
    """Up to ``count`` different versions; values that give no usable answer are passed over. The
    same seed gives the same versions, so what was previewed is what is created."""
    check(content, variables, expression)
    parsed = formula.parse(expression)
    ranges = {v.name: _range(v) for v in variables}
    whole = content.get("question_type") != "NUMERICAL"
    chooser = random.Random(seed)  # noqa: S311 - which numbers to use, nothing secret
    seen: set[tuple[Decimal, ...]] = set()
    found: list[Version] = []
    for _ in range(count * 40):
        if len(found) == count:
            break
        picked = {
            name: low + step * chooser.randrange(steps)
            for name, (low, step, steps) in ranges.items()
        }
        key = tuple(picked.values())
        if key in seen:
            continue
        seen.add(key)
        try:
            exact = formula.evaluate(parsed, picked)
            answer = exact.quantize(Decimal(1) if whole else Decimal("0.01"), ROUND_HALF_UP)
        except formula.FormulaError, InvalidOperation:
            continue
        if whole and answer != exact:
            continue
        shown = {name: f"{value:f}" for name, value in picked.items()}
        answer_text = f"{answer:f}"
        filled = fill(content, {**shown, ANSWER: answer_text})
        filled["answer"] = (
            {"value": int(answer)} if whole else {"mode": "exact", "value": answer_text}
        )
        # An answer the coaching's limits refuse (negative, too large) is not offered.
        if any(
            f.level is Level.ERROR and f.path.startswith("answer") for f in validate_content(filled)
        ):
            continue
        found.append(Version(shown, answer_text, filled))
    return found


def _own_content(session: Session, principal: Principal, question_id: UUID) -> dict[str, Any]:
    require(principal, Action.CREATE_QUESTIONS)
    return service.get_question(session, principal, question_id).revision.content


def get_template(
    session: Session, principal: Principal, question_id: UUID
) -> QuestionTemplate | None:
    _own_content(session, principal, question_id)  # not found if they may not open it
    return session.get(QuestionTemplate, (principal.tenant_context.organization_id, question_id))


def save_template(
    session: Session,
    principal: Principal,
    question_id: UUID,
    variables: list[Variable],
    expression: str,
    *,
    request_id: str | None,
) -> QuestionTemplate:
    require(principal, Action.CREATE_QUESTIONS)
    view = service.get_question(session, principal, question_id)
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:
        raise NotFound("No such question.")
    if not may_access_draft(principal, view.master.created_by):
        raise Conflict("You cannot edit this question.", code="TEMPLATE_NOT_EDITABLE")
    check(view.revision.content, variables, expression)
    row = session.get(QuestionTemplate, (organization_id, question_id))
    if row is None:
        row = QuestionTemplate(organization_id=organization_id, question_id=question_id)
        session.add(row)
    row.variables = [
        {"name": v.name, "minimum": v.minimum, "maximum": v.maximum, "step": v.step}
        for v in variables
    ]
    row.formula = expression
    row.updated_by = principal.user_id
    session.flush()
    _audit(session, principal, question_id, "TEMPLATE_SAVED", {"formula": expression}, request_id)
    return row


def generate(
    session: Session,
    principal: Principal,
    question_id: UUID,
    *,
    count: int,
    seed: int,
    create: bool,
    request_id: str | None,
) -> list[tuple[Version, UUID | None, str | None]]:
    content = _own_content(session, principal, question_id)
    row = get_template(session, principal, question_id)
    if row is None:
        raise NotFound("This question has no template.")
    variables = [Variable(**v) for v in row.variables]
    versions = make_versions(content, variables, row.formula, count=count, seed=seed)
    if not create:
        return [(version, None, None) for version in versions]
    made: list[tuple[Version, UUID | None, str | None]] = []
    for version in versions:
        view = service.create_question(
            session, principal, version.content, idempotency_key=None, request_id=request_id
        )
        made.append((version, view.master.id, view.master.code))
    _audit(
        session,
        principal,
        question_id,
        "TEMPLATE_VERSIONS_MADE",
        {"seed": seed, "question_ids": [str(i) for _, i, _ in made]},
        request_id,
    )
    return made


def _audit(
    session: Session,
    principal: Principal,
    question_id: UUID,
    action: str,
    after: dict[str, Any],
    request_id: str | None,
) -> None:
    organization_id = principal.tenant_context.organization_id
    record_event(
        session,
        action=action,
        entity_type="question",
        entity_id=question_id,
        organization_id=organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before=None,
        after=after,
    )
