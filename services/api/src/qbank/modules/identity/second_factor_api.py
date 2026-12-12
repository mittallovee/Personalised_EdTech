"""Second factor for platform admins: the endpoints (B-12, ADR-0027).

These are the only endpoints a half-signed-in platform admin may use besides ``/me`` and sign-out
(they depend on ``SignedInPrincipal``); everything else answers ``SECOND_FACTOR_REQUIRED``.

A wrong code is counted and the count **committed** before the error is raised, otherwise the
rollback of the failed request would also roll back the count and the lock would never come.
"""

import math
from datetime import UTC, datetime
from typing import Annotated, Any, NoReturn
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, Request
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from qbank.core.auth import CurrentPrincipal, Principal, SignedInPrincipal
from qbank.core.clientip import client_address
from qbank.core.db import Database, get_database
from qbank.core.errors import (
    AppError,
    Conflict,
    NotFound,
    TooManyRequests,
    Unauthenticated,
    ValidationFailed,
)
from qbank.core.metrics import RATE_LIMITED, SECOND_FACTOR_CHECKS
from qbank.core.ratelimit import LoginRateLimiter
from qbank.core.secretbox import Keyring, KeyUnreadable
from qbank.modules.audit.public import record_event
from qbank.modules.identity import second_factor
from qbank.modules.identity.schemas import (
    ConfirmEnrolmentRequest,
    EnrolmentStart,
    RecoveryCodes,
    SecondFactorStatus,
    VerifyRequest,
    VerifyResponse,
)
from qbank.modules.identity.second_factor import Check

router = APIRouter(prefix="/api/v1/auth/2fa", tags=["identity"])
log = structlog.get_logger("qbank.identity")

_ONLY_ADMINS = "Two-factor sign-in is only for platform admins."
_PENDING_OK = (
    "Usable while the second factor is still pending: it is how a platform admin finishes"
    " signing in."
)


class SecondFactorUnavailable(AppError):
    status_code = 503
    code = "SECOND_FACTOR_UNAVAILABLE"


def _unreadable() -> NoReturn:
    raise SecondFactorUnavailable(
        "Your stored second-factor secret cannot be opened with this server's master key (it was"
        " changed or removed). Ask whoever runs the server to reset your second factor."
    )


def _keyring(request: Request) -> Keyring:
    keyring: Keyring | None = request.app.state.ai_keyring
    if keyring is None:
        raise SecondFactorUnavailable(
            "Second-factor sign-in needs the server's master key (AI_KEYS_MASTER_KEY), which is"
            " not set. Ask whoever runs the server."
        )
    return keyring


def _admin(principal: Principal) -> UUID:
    if not principal.is_platform_admin:
        raise NotFound(_ONLY_ADMINS)
    return principal.user_id


def _throttle(request: Request, user_id: UUID) -> None:
    """Per client address and per account, on top of the account lock in the database."""
    limiter: LoginRateLimiter = request.app.state.login_limiter
    wait = limiter.check(client_address(request), f"2fa:{user_id}")
    if wait:
        RATE_LIMITED.labels("second_factor").inc()
        raise TooManyRequests(
            "Too many attempts. Please wait and try again.", retry_after_seconds=wait
        )


def _locked(session: Session, user_id: UUID) -> NoReturn:
    until = second_factor.status(session, user_id).locked_until
    wait = max(1, math.ceil((until - datetime.now(UTC)).total_seconds())) if until else 60
    raise TooManyRequests(
        "Too many wrong codes. Wait a few minutes, or use a recovery code.",
        retry_after_seconds=wait,
    )


def _no_session() -> NoReturn:
    raise Unauthenticated("Please sign in.")


def _audit(
    session: Session,
    principal: Principal,
    action: str,
    request: Request,
    **after: Any,
) -> None:
    record_event(
        session,
        action=action,
        entity_type="user",
        entity_id=principal.user_id,
        organization_id=principal.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=True,
        request_id=request.state.request_id,
        after=after or None,
    )


@router.get(
    "",
    summary="Where this platform admin stands with the second factor",
    description=_PENDING_OK,
    responses={404: {"description": "Not a platform admin"}},
)
def get_status(
    principal: SignedInPrincipal, database: Annotated[Database, Depends(get_database)]
) -> SecondFactorStatus:
    user_id = _admin(principal)
    with database.transaction(principal.tenant_context) as session:
        state = second_factor.status(session, user_id)
    return SecondFactorStatus(
        enrolled=state.enrolled,
        session_verified=not principal.second_factor_pending,
        recovery_remaining=state.recovery_remaining,
        locked_until=state.locked_until,
    )


@router.post(
    "/enrol",
    summary="Start setting up an authenticator app",
    description=f"{_PENDING_OK} Makes a new secret (calling it again before the first code is"
    " confirmed starts over) and returns it as text and as a QR code. Nothing is switched on until"
    " `/confirm` receives a right code.",
    responses={
        404: {"description": "Not a platform admin"},
        409: {"description": "Already set up (`SECOND_FACTOR_ALREADY_ENROLLED`)"},
        503: {"description": "The server has no master key (`SECOND_FACTOR_UNAVAILABLE`)"},
    },
)
def enrol(
    principal: SignedInPrincipal,
    request: Request,
    database: Annotated[Database, Depends(get_database)],
) -> EnrolmentStart:
    user_id = _admin(principal)
    keyring = _keyring(request)
    with database.transaction(principal.tenant_context) as session:
        started = second_factor.begin_enrolment(session, keyring, user_id, principal.display_name)
    if started is None:
        raise Conflict(
            "Second-factor sign-in is already set up for this account.",
            code="SECOND_FACTOR_ALREADY_ENROLLED",
        )
    return EnrolmentStart(
        secret=started.secret,
        otpauth_uri=started.uri,
        qr_png_base64=second_factor.qr_png_base64(started.uri),
    )


@router.post(
    "/confirm",
    summary="Switch the second factor on with the first code",
    description=f"{_PENDING_OK} A right code switches it on, marks this session verified and"
    " returns the 10 recovery codes, **this one time only**. Wrong codes are counted; five in a"
    " row lock the check for 15 minutes.",
    responses={
        404: {"description": "Not a platform admin"},
        409: {"description": "Nothing to confirm (`SECOND_FACTOR_NOT_STARTED`)"},
        422: {"description": "The code is wrong (`SECOND_FACTOR_CODE_INVALID`)"},
        429: {"description": "Too many wrong codes; see the Retry-After header"},
        503: {"description": "The server has no master key (`SECOND_FACTOR_UNAVAILABLE`)"},
    },
)
def confirm(
    body: ConfirmEnrolmentRequest,
    principal: SignedInPrincipal,
    request: Request,
    database: Annotated[Database, Depends(get_database)],
) -> RecoveryCodes:
    user_id = _admin(principal)
    keyring = _keyring(request)
    _throttle(request, user_id)
    session_id = principal.session_id or _no_session()
    try:
        with database.transaction(principal.tenant_context) as session:
            result, codes = second_factor.confirm_enrolment(
                session, keyring, user_id, session_id, body.code
            )
            if result is Check.OK:
                _audit(session, principal, "PLATFORM_2FA_ENROLLED", request)
            elif result is Check.WRONG:
                _audit(session, principal, "PLATFORM_2FA_FAILED", request, kind="enrol")
            if result is Check.LOCKED:
                _locked(session, user_id)
    except KeyUnreadable:
        _unreadable()
    except DBAPIError as problem:
        if "no live session" in str(problem):
            _no_session()
        raise
    SECOND_FACTOR_CHECKS.labels("enrol", result.value.lower()).inc()
    if result is Check.NOT_ENROLLED:
        raise Conflict(
            "Start setting up the authenticator app first.", code="SECOND_FACTOR_NOT_STARTED"
        )
    if result is Check.WRONG:
        raise ValidationFailed(
            "That code is not right. Check the app and try the newest code.",
            code="SECOND_FACTOR_CODE_INVALID",
        )
    log.info("second_factor_enrolled", user_id=str(user_id))
    return RecoveryCodes(recovery_codes=codes)


@router.post(
    "/verify",
    summary="Finish signing in with a code or a recovery code",
    description=f"{_PENDING_OK} Send `code` (the 6 digits) or `recovery_code` (each works once,"
    " also while the 6-digit check is locked). Five wrong 6-digit codes in a row lock that check"
    " for 15 minutes.",
    responses={
        404: {"description": "Not a platform admin"},
        409: {"description": "Not set up yet, or already verified"},
        422: {"description": "The code is wrong (`SECOND_FACTOR_CODE_INVALID`)"},
        429: {"description": "Too many wrong codes; see the Retry-After header"},
        503: {"description": "The server has no master key (`SECOND_FACTOR_UNAVAILABLE`)"},
    },
)
def verify(
    body: VerifyRequest,
    principal: SignedInPrincipal,
    request: Request,
    database: Annotated[Database, Depends(get_database)],
) -> VerifyResponse:
    user_id = _admin(principal)
    if not principal.second_factor_pending:
        raise Conflict("This session is already verified.", code="SECOND_FACTOR_ALREADY_VERIFIED")
    keyring = _keyring(request)
    _throttle(request, user_id)
    session_id = principal.session_id or _no_session()
    kind = "recovery" if body.recovery_code is not None else "code"
    remaining = 0
    try:
        with database.transaction(principal.tenant_context) as session:
            if body.recovery_code is not None:
                left = second_factor.use_recovery_code(
                    session, user_id, session_id, body.recovery_code
                )
                if left is None:
                    # Wrong recovery codes count too, but only as noise: it is the 6-digit check
                    # they lock, and recovery codes themselves are never locked out.
                    state = second_factor.status(session, user_id)
                    result = Check.WRONG if state.enrolled else Check.NOT_ENROLLED
                    if result is Check.WRONG:
                        second_factor.register_failure(session, user_id)
                else:
                    result, remaining = Check.OK, left
            else:
                result = second_factor.verify_code(
                    session, keyring, user_id, session_id, body.code or ""
                )
            if result is Check.OK:
                if kind == "code":
                    remaining = second_factor.status(session, user_id).recovery_remaining
                _audit(
                    session,
                    principal,
                    "PLATFORM_2FA_RECOVERY_USED" if kind == "recovery" else "PLATFORM_2FA_VERIFIED",
                    request,
                    **({"remaining": remaining} if kind == "recovery" else {}),
                )
            elif result is Check.WRONG:
                _audit(session, principal, "PLATFORM_2FA_FAILED", request, kind=kind)
            if result is Check.LOCKED:
                _locked(session, user_id)
    except KeyUnreadable:
        _unreadable()
    except DBAPIError as problem:
        if "no live session" in str(problem):
            _no_session()
        raise
    SECOND_FACTOR_CHECKS.labels(kind, result.value.lower()).inc()
    if result is Check.NOT_ENROLLED:
        raise Conflict("Set up the authenticator app first.", code="SECOND_FACTOR_NOT_ENROLLED")
    if result is Check.WRONG:
        raise ValidationFailed(
            "That code is not right. Check the app and try the newest code.",
            code="SECOND_FACTOR_CODE_INVALID",
        )
    if kind == "recovery":
        log.warning("second_factor_recovery_code_used", user_id=str(user_id), remaining=remaining)
    return VerifyResponse(recovery_remaining=remaining)


@router.post(
    "/recovery-codes",
    summary="Make a new set of recovery codes",
    description="Replaces all the old codes, used or not, with 10 new ones, shown **this one time"
    " only**. Needs a session that has passed the second factor.",
    responses={
        404: {"description": "Not a platform admin"},
        409: {"description": "Not set up (`SECOND_FACTOR_NOT_ENROLLED`)"},
    },
)
def new_recovery_codes(
    principal: CurrentPrincipal,
    request: Request,
    database: Annotated[Database, Depends(get_database)],
) -> RecoveryCodes:
    user_id = _admin(principal)
    with database.transaction(principal.tenant_context) as session:
        codes = second_factor.replace_recovery_codes(session, user_id)
        if codes is not None:
            _audit(session, principal, "PLATFORM_2FA_CODES_REGENERATED", request)
    if codes is None:
        raise Conflict("Set up the authenticator app first.", code="SECOND_FACTOR_NOT_ENROLLED")
    return RecoveryCodes(recovery_codes=codes)
