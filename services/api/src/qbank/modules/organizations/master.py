"""The Master coaching (M14 14a, L-01): the platform owner's own coaching, made by the operator.

Run as the table owner by ``qbank create-platform-admin`` and ``qbank ensure-master``. The app role
cannot write ``organizations.is_master`` at all (migration 0069), so no request can make or change
the Master. Safe to repeat: with the Master and its Owner in place, nothing changes.
"""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select

from qbank.core.db import Database
from qbank.core.errors import Conflict
from qbank.core.ids import new_id
from qbank.core.tenancy import TenantContext, apply_tenant_context
from qbank.modules.audit.public import record_event
from qbank.modules.organizations.models import Membership, Organization

MASTER_NAME = "Master bank"


@dataclass(frozen=True, slots=True)
class MasterResult:
    organization_id: UUID
    created: bool  # the coaching was made by this call
    owner_added: bool  # the person was made its Owner (or put back as Owner) by this call
    other_owner: bool = False  # someone else already owns it, so this person was left alone


def ensure_master(owner_database: Database, owner_user_id: UUID) -> MasterResult:
    """Make the Master coaching if there is none, and make ``owner_user_id`` its Owner.

    A coaching has one Owner (a database rule). If the Master already has an Owner who is someone
    else (a second platform admin), nothing is changed for this person: platform admins reach the
    Master by acting in it, like any coaching.

    ``owner_user_id`` must be an existing platform admin (the caller checks). A person belongs to
    one coaching (B-07): someone already in another is refused (``MASTER_OWNER_HAS_COACHING``).
    """
    with owner_database.transaction(TenantContext(is_platform=True)) as session:
        master = session.scalars(
            select(Organization).where(Organization.is_master.is_(True))
        ).first()
        created = master is None
        if master is None:
            master = Organization(id=new_id(), display_name=MASTER_NAME, is_master=True)
            session.add(master)
            session.flush()
            record_event(
                session,
                action="MASTER_COACHING_CREATED",
                entity_type="organization",
                entity_id=master.id,
                organization_id=master.id,
                actor_user_id=None,
                actor_is_platform=True,
                after={"display_name": master.display_name},
            )
        apply_tenant_context(
            session,
            TenantContext(organization_id=master.id, user_id=owner_user_id, is_platform=True),
        )
        other_owner = session.scalars(
            select(Membership.id).where(
                Membership.organization_id == master.id,
                Membership.role == "OWNER",
                Membership.status == "ACTIVE",
                Membership.user_id != owner_user_id,
            )
        ).first()
        if other_owner is not None:
            return MasterResult(master.id, created, False, other_owner=True)
        membership = session.scalars(
            select(Membership).where(
                Membership.user_id == owner_user_id, Membership.status == "ACTIVE"
            )
        ).first()
        owner_added = False
        if membership is None:
            session.add(Membership(organization_id=master.id, user_id=owner_user_id, role="OWNER"))
            owner_added = True
        elif membership.organization_id != master.id:
            raise Conflict(
                "This person already belongs to another coaching and cannot also own the Master.",
                code="MASTER_OWNER_HAS_COACHING",
            )
        elif membership.role != "OWNER":
            membership.role = "OWNER"
            membership.revision += 1
            owner_added = True
        if owner_added:
            session.flush()
            record_event(
                session,
                action="MASTER_OWNER_ASSIGNED",
                entity_type="organization",
                entity_id=master.id,
                organization_id=master.id,
                actor_user_id=None,
                actor_is_platform=True,
                after={"user_id": str(owner_user_id)},
            )
        return MasterResult(master.id, created, owner_added)
