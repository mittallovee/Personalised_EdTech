"""N-02: a settings error names the setting that is wrong, never the values that were given.

These errors reach the terminal and the server's logs, and the values include keys and passwords.
"""

import pytest
from pydantic import ValidationError

from qbank.core.config import Settings

# Stands for a secret. Not shaped like a real key, so the secret scanner leaves it alone.
MARKER = "zzzz-not-a-real-value"


def test_a_missing_setting_does_not_print_the_other_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("AI_KEYS_MASTER_KEY", MARKER)

    with pytest.raises(ValidationError) as caught:
        Settings()  # type: ignore[call-arg]

    message = str(caught.value)
    assert "database_url" in message
    assert "input_value" not in message
    assert MARKER[:4] not in message


def test_a_broken_rule_does_not_print_the_values() -> None:
    with pytest.raises(ValidationError, match="STORAGE_S3_BUCKET") as caught:
        Settings(database_url=f"postgresql+psycopg://{MARKER}/y", storage_backend="s3")

    message = str(caught.value)
    assert "input_value" not in message
    assert MARKER[:4] not in message
