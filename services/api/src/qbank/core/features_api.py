"""Which feature flags are on (K-12): the web app asks, to hide screens of features that are off."""

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from qbank.core.auth import CurrentPrincipal

router = APIRouter(prefix="/api/v1", tags=["features"])


class FeatureFlagsOut(BaseModel):
    enabled: list[str] = Field(
        description="Names of the features switched on in this deployment, sorted. Not listed: off."
    )


@router.get(
    "/features", summary="Which features are switched on", description="Any signed-in user."
)
def list_features(request: Request, _principal: CurrentPrincipal) -> FeatureFlagsOut:
    return FeatureFlagsOut(enabled=sorted(request.app.state.settings.enabled_flags))
