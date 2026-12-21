import pytest
from sqlalchemy import text

from qbank import cli
from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from tests.integration.conftest import MigratedDatabase


@pytest.fixture
def owner_env(monkeypatch: pytest.MonkeyPatch, isolated_database: MigratedDatabase) -> None:
    monkeypatch.setenv("MIGRATION_DATABASE_URL", isolated_database.owner_url)
    monkeypatch.setattr(cli.getpass, "getpass", lambda _prompt: "a-long-enough-password")


@pytest.mark.usefixtures("owner_env")
def test_create_platform_admin_once(capsys: pytest.CaptureFixture[str]) -> None:
    args = ["create-platform-admin", "--email", "boss@example.com", "--name", "Boss"]

    assert cli.main(args) == 0
    assert "Platform admin created: boss@example.com" in capsys.readouterr().out
    assert cli.main(args) == 1  # same email again
    assert "already exists" in capsys.readouterr().err


@pytest.mark.usefixtures("owner_env")
def test_no_master_leaves_the_admin_outside_any_coaching(
    capsys: pytest.CaptureFixture[str], isolated_database: MigratedDatabase
) -> None:
    args = ["create-platform-admin", "--no-master", "--email", "x@example.com", "--name", "X"]

    assert cli.main(args) == 0
    assert "Master" not in capsys.readouterr().out
    database = Database(isolated_database.owner_url)
    with database.transaction(TenantContext(is_platform=True)) as session:
        assert session.scalar(text("SELECT count(*) FROM organizations")) == 0
    database.dispose()


@pytest.mark.usefixtures("owner_env")
def test_create_platform_admin_rejects_bad_email() -> None:
    assert cli.main(["create-platform-admin", "--email", "not-an-email", "--name", "X"]) == 2
