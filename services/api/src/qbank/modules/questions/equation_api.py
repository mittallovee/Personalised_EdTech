"""A pasted MathML equation as LaTeX (M9 9d, D-06, ADR-0029).

Stateless: nothing is stored and no database is read. Whoever may write questions may paste an
equation; the text is untrusted, so it is bounded and read without entities (``core/mathconv``).
"""

from typing import Annotated, Any

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from qbank.core.auth import CurrentPrincipal
from qbank.core.errors import ValidationFailed
from qbank.core.mathconv import MAX_INPUT_CHARS, Unsupported, mathml_to_latex
from qbank.core.permissions import Action, require

router = APIRouter(prefix="/api/v1/equations", tags=["questions"])


class MathmlIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mathml: Annotated[str, Field(min_length=1, max_length=MAX_INPUT_CHARS)]


class LatexOut(BaseModel):
    latex: str


_REFUSED: dict[int | str, dict[str, Any]] = {
    422: {
        "description": "Not MathML, too long or too complicated (`MATHML_INVALID`), or it uses a"
        " part that is not converted yet (`MATHML_NOT_SUPPORTED`)"
    },
    403: {"description": "Your role may not write questions (`PERMISSION_DENIED`)"},
}


@router.post(
    "/from-mathml",
    summary="Turn a pasted MathML equation into LaTeX",
    description="Anyone who may write questions. Stateless: nothing is saved. The result is a"
    " suggestion for the equation box; a person checks it. An equation with a part we do not"
    " convert is refused whole (`MATHML_NOT_SUPPORTED`), never guessed.",
    responses=_REFUSED,
)
def from_mathml(body: MathmlIn, principal: CurrentPrincipal) -> LatexOut:
    require(principal, Action.CREATE_QUESTIONS)
    try:
        return LatexOut(latex=mathml_to_latex(body.mathml))
    except Unsupported as why:
        raise ValidationFailed(
            f"This equation uses a part we cannot convert yet ({why}). Type it, or use the"
            " visual editor.",
            code="MATHML_NOT_SUPPORTED",
        ) from None
    except ValueError as why:
        raise ValidationFailed(str(why), code="MATHML_INVALID") from None
