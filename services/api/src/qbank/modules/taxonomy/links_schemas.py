"""Shapes of the prerequisite-link routes (M10, C-07, C-08)."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from qbank.core.pagination import PageInfo
from qbank.modules.taxonomy.schemas import ConceptOut, NodeState, no_control_characters

LinkState = Literal["PROPOSED", "APPROVED", "REJECTED"]
LinkSource = Literal["AI", "PERSON"]

# One plain line of text; never shown as HTML.
Reason = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=300),
    AfterValidator(no_control_characters),
]


class CreateLink(BaseModel):
    prerequisite_id: UUID = Field(description="The concept to learn first.")
    dependent_id: UUID = Field(description="The concept that needs it.")
    reason: Reason = Field(default="", description="Why, in one line (optional).")


class ConceptRef(BaseModel):
    id: UUID
    name: str
    subject_id: UUID
    state: NodeState = Field(description="DEPRECATED concepts keep their links, shown greyed.")


class LinkOut(BaseModel):
    id: UUID
    prerequisite: ConceptRef
    dependent: ConceptRef
    state: LinkState
    source: LinkSource
    reason: str
    decided_by: UUID | None
    decided_at: datetime | None
    revision: int
    created_at: datetime


class LinkPage(BaseModel):
    data: list[LinkOut]
    page: PageInfo


class NeighbourEdge(BaseModel):
    id: UUID
    prerequisite_id: UUID
    dependent_id: UUID
    reason: str
    source: LinkSource


class Neighbourhood(BaseModel):
    """What a concept leads to and needs, by approved links, up to ``depth`` steps each way."""

    concept_id: UUID
    depth: int
    nodes: list[ConceptRef] = Field(description="The concept itself and every concept in `edges`.")
    edges: list[NeighbourEdge]
    truncated: bool = Field(description="True when more links exist than were returned.")


class MergeConcept(BaseModel):
    target_id: UUID = Field(description="The concept to merge into: it stays, the other redirects.")


class MergeReport(BaseModel):
    """What a merge does (or did). Sent as a preview first, so nobody merges blind."""

    source_id: UUID
    source_name: str
    target_id: UUID
    target_name: str
    aliases_added: list[str] = Field(description="The merged concept's name and aliases.")
    links_moved: int
    links_dropped: int = Field(description="Links that would be duplicates or links to itself.")
    redirected_before: int = Field(description="Earlier merges that now point at the target.")
    questions_tagged: int = Field(description="Questions that carry the merged concept (a number).")


class MergeResult(BaseModel):
    concept: ConceptOut = Field(description="The merged concept, now redirecting to the target.")
    report: MergeReport
