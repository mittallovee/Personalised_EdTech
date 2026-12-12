from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, model_validator


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class MyOrganization(BaseModel):
    id: UUID
    display_name: str
    role: str
    grants: list[str] = Field(
        description="Grants in effect (Owner and admins hold all of them), sorted by name."
    )


class Me(BaseModel):
    id: UUID
    display_name: str
    is_platform_admin: bool
    second_factor: Literal["NOT_REQUIRED", "PENDING", "VERIFIED"] = Field(
        description="Platform admins must pass a second factor each time they sign in (B-12)."
        " `PENDING`: signed in with the password only, so every endpoint except"
        " `/auth/2fa/*`, `/me` and sign-out answers `SECOND_FACTOR_REQUIRED`.",
    )
    organization: MyOrganization | None
    acting_organization_id: UUID | None
    acting_organization_name: str | None = Field(
        default=None, description="Name of the coaching a platform admin is acting in."
    )


class LoginResponse(BaseModel):
    user: Me
    csrf_token: str = Field(description="Send back in the X-CSRF-Token header on changes.")


class RedeemLinkRequest(BaseModel):
    token: str = Field(min_length=20, max_length=100, description="The part after # in the link.")
    password: str = Field(
        min_length=12, max_length=128, description="The new password (at least 12 characters)."
    )


class AuthMethods(BaseModel):
    password: bool = Field(description="Sign-in with email and password is always available.")
    google: bool = Field(description="Google sign-in is set up on this server; show its button.")


class GoogleStartRequest(BaseModel):
    purpose: Literal["SIGN_IN"] = Field(description="What the person is doing at Google.")
    return_origin: str = Field(
        max_length=200,
        description="The web address the person is on; must be one of ALLOWED_ORIGINS.",
        examples=["http://localhost:3000"],
    )


class GoogleActivationStartRequest(BaseModel):
    return_origin: str = Field(
        max_length=200,
        description="The web address the person is on; must be one of ALLOWED_ORIGINS.",
        examples=["http://localhost:3000"],
    )
    link_token: str = Field(
        min_length=20, max_length=100, description="The part after # in the activation link."
    )


class GoogleStartResponse(BaseModel):
    authorization_url: str = Field(description="Send the person's browser here.")


class GoogleLinkStartRequest(BaseModel):
    return_origin: str = Field(
        max_length=200,
        description="The web address the person is on; must be one of ALLOWED_ORIGINS.",
        examples=["http://localhost:3000"],
    )
    password: str = Field(
        min_length=1,
        max_length=128,
        description="The account's current password: a session alone never links Google.",
    )


class GoogleStatus(BaseModel):
    linked: bool
    email: str | None = Field(description="The Google account's email when it was linked.")


class LoginMethods(BaseModel):
    password: bool = Field(description="The account has a password.")
    google: GoogleStatus


class SecondFactorStatus(BaseModel):
    enrolled: bool = Field(description="An authenticator app has been set up and confirmed.")
    session_verified: bool = Field(description="This session has passed the second factor.")
    recovery_remaining: int = Field(description="Recovery codes not used yet.")
    locked_until: datetime | None = Field(
        description="Set while too many wrong codes were entered; codes are refused until then."
    )


class EnrolmentStart(BaseModel):
    secret: str = Field(description="The secret as text, for typing into an authenticator app.")
    otpauth_uri: str = Field(description="What the QR code carries.")
    qr_png_base64: str = Field(description="The QR code as a PNG picture, base64.")


class ConfirmEnrolmentRequest(BaseModel):
    code: str = Field(min_length=1, max_length=20, description="The first 6-digit code.")


class RecoveryCodes(BaseModel):
    recovery_codes: list[str] = Field(
        description="Shown this one time only. Each works once, in place of a 6-digit code."
    )


class VerifyRequest(BaseModel):
    code: str | None = Field(default=None, max_length=20, description="The 6-digit code.")
    recovery_code: str | None = Field(
        default=None, max_length=40, description="A recovery code, instead of a 6-digit code."
    )

    @model_validator(mode="after")
    def _exactly_one(self) -> VerifyRequest:
        if (self.code is None) == (self.recovery_code is None):
            raise ValueError("send either code or recovery_code")
        return self


class VerifyResponse(BaseModel):
    recovery_remaining: int = Field(description="Recovery codes left after this sign-in.")
