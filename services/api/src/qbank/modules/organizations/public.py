"""Public interface of the organizations module. Other modules import only from here."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from qbank.modules.organizations.master import MasterResult as MasterResult
from qbank.modules.organizations.master import ensure_master as ensure_master
from qbank.modules.organizations.models import Membership, MembershipGrant, Organization


def master_id(session: Session) -> UUID | None:
    """Resolve the single Master in a platform transaction."""
    return session.scalar(select(Organization.id).where(Organization.is_master.is_(True)))


def active_owner(session: Session, organization_id: UUID) -> UUID | None:
    """Keep the active Owner in place until this tenant transaction finishes."""
    return session.scalar(
        select(Membership.user_id)
        .where(
            Membership.organization_id == organization_id,
            Membership.role == "OWNER",
            Membership.status == "ACTIVE",
        )
        .with_for_update()
    )


@dataclass(frozen=True, slots=True)
class MembershipInfo:
    membership_id: UUID
    organization_id: UUID
    role: str


@dataclass(frozen=True, slots=True)
class OrganizationInfo:
    id: UUID
    display_name: str
    status: str


def find_active_membership(session: Session, user_id: UUID) -> MembershipInfo | None:
    """The user's active membership (at most one, B-07). Needs ``user_id`` in the tenant context."""
    row = session.scalars(
        select(Membership).where(Membership.user_id == user_id, Membership.status == "ACTIVE")
    ).first()
    if row is None:
        return None
    return MembershipInfo(row.id, row.organization_id, row.role)


def get_organization(session: Session, organization_id: UUID) -> OrganizationInfo | None:
    """Needs that coaching (or platform authority) in the tenant context."""
    row = session.get(Organization, organization_id)
    if row is None:
        return None
    return OrganizationInfo(row.id, row.display_name, row.status)


def membership_grants(session: Session, membership_id: UUID) -> frozenset[str]:
    """The faculty grants of a membership. Needs its coaching in the tenant context."""
    return frozenset(
        session.scalars(
            select(MembershipGrant.grant_name).where(MembershipGrant.membership_id == membership_id)
        )
    )


def lock_membership(session: Session, membership_id: UUID) -> None:
    """Hold the membership row until the transaction ends, so changes for one member (e.g. issuing
    a new link) run one after another. Needs its coaching in the tenant context."""
    session.execute(select(Membership.id).where(Membership.id == membership_id).with_for_update())


def grant_holder_count(session: Session, organization_id: UUID, grant_name: str) -> int:
    """How many active members hold a review right (the Owner and admins hold every one), for the
    "reviewer must differ" check (E-03, M8-D2). Needs that coaching in the tenant context."""
    granted = select(MembershipGrant.membership_id).where(
        MembershipGrant.organization_id == organization_id,
        MembershipGrant.grant_name == grant_name,
    )
    return int(
        session.scalar(
            select(func.count())
            .select_from(Membership)
            .where(
                Membership.organization_id == organization_id,
                Membership.status == "ACTIVE",
                or_(Membership.role.in_(("OWNER", "ADMIN")), Membership.id.in_(granted)),
            )
        )
        or 0
    )


def admin_user_ids(session: Session, organization_id: UUID) -> list[UUID]:
    """The Owner and admins of a coaching, for notices that go to them. Needs that coaching in the
    tenant context."""
    return list(
        session.scalars(
            select(Membership.user_id).where(
                Membership.organization_id == organization_id,
                Membership.status == "ACTIVE",
                Membership.role.in_(("OWNER", "ADMIN")),
            )
        )
    )
