"""K-12: feature flags. A feature can ship switched off and be switched on by a setting.

Every flag is listed in one place; an unknown name stops the app at start-up (so a typo cannot leave
a feature silently off); a route behind a flag does not exist (404) while it is off.
"""

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from qbank.core import flags
from qbank.core.config import AppEnv, Settings
from qbank.core.errors import AppError
from qbank.core.flags import parse, require_flag


def settings(**changes: object) -> Settings:
    return Settings(app_env=AppEnv.TEST, database_url="postgresql://unused", **changes)  # type: ignore[arg-type]


@pytest.fixture
def one_flag(monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setitem(flags.KNOWN, "demo_feature", "A made-up feature for the tests.")
    return "demo_feature"


def test_nothing_is_on_by_default() -> None:
    assert settings().enabled_flags == frozenset()


def test_names_are_read_from_a_comma_separated_setting(one_flag: str) -> None:
    assert parse(" demo_feature ,, demo_feature") == frozenset({one_flag})
    assert parse("") == frozenset()
    assert settings(feature_flags="demo_feature").enabled_flags == frozenset({one_flag})


def test_a_name_that_is_not_listed_is_refused_with_the_known_names(one_flag: str) -> None:
    with pytest.raises(ValueError, match=r"Unknown feature flag.*typo_feature.*demo_feature"):
        parse("typo_feature")
    # ... and so is the whole application settings object: a typo stops the app at start-up.
    with pytest.raises(ValueError, match="Unknown feature flag"):
        settings(feature_flags="demo_featur")


def test_with_no_flags_listed_any_name_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(flags, "KNOWN", {})  # whatever is really listed today
    with pytest.raises(ValueError, match="none exist yet"):
        parse("anything")


def test_a_route_cannot_be_guarded_by_a_flag_that_is_not_listed() -> None:
    with pytest.raises(ValueError, match="not listed"):
        require_flag("not_listed")


def _app(enabled: str) -> TestClient:
    app = FastAPI()
    app.state.settings = settings(feature_flags=enabled)

    @app.exception_handler(AppError)
    def handle(_request: object, error: AppError):  # type: ignore[no-untyped-def]
        from fastapi.responses import JSONResponse

        return JSONResponse({"error": {"code": error.code}}, status_code=error.status_code)

    @app.get("/new-feature", dependencies=[Depends(require_flag("demo_feature"))])
    def new_feature() -> dict[str, str]:
        return {"hello": "world"}

    return TestClient(app)


def test_a_guarded_route_answers_404_while_its_flag_is_off(one_flag: str) -> None:
    off = _app("").get("/new-feature")
    assert off.status_code == 404 and off.json()["error"]["code"] == "NOT_FOUND"


def test_a_guarded_route_works_once_its_flag_is_on(one_flag: str) -> None:
    on = _app("demo_feature").get("/new-feature")
    assert on.status_code == 200 and on.json() == {"hello": "world"}
