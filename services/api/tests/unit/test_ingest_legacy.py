"""M9 9b (T79, part): old Word files are checked, then converted to PDF only in the sandbox.

Real LibreOffice is used where it is installed (CI installs it); the checks that need none run
everywhere. What is proved: only a real, unprotected Word document gets as far as the converter;
the converter gets a fresh profile with macros and link updates off, a minimal environment (none of
the process's secrets) and a time limit that kills the whole group; nothing is left behind.
"""

import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from qbank.modules.ingestion.render import legacy, pdf
from qbank.modules.ingestion.render.errors import RenderError

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "legacy"
DOC = (FIXTURES / "paper.doc").read_bytes()
XLS = (FIXTURES / "sheet.xls").read_bytes()
needs_libreoffice = pytest.mark.skipif(
    legacy.soffice_path() is None, reason="LibreOffice is not installed here (CI installs it)"
)
needs_linux_process_controls = pytest.mark.skipif(
    sys.platform == "win32", reason="the converter only runs in the Linux worker (CI runs this)"
)


def code_of(data: bytes) -> str:
    with pytest.raises(RenderError) as raised:
        legacy.check_word_document(data)
    return raised.value.code


def test_a_real_word_document_passes_the_check() -> None:
    legacy.check_word_document(DOC)  # no error


@pytest.mark.parametrize(
    "data",
    [XLS, b"", b"%PDF-1.7 not a compound file", b"x" * 4096],
)
def test_anything_else_is_not_a_word_file(data: bytes) -> None:
    assert code_of(data) == "NOT_A_WORD_FILE"  # an old spreadsheet, a PDF, noise, nothing


def test_a_bare_header_is_unreadable() -> None:
    assert code_of(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1") == "UNREADABLE_DOCUMENT"


def test_a_damaged_compound_file_is_unreadable_not_a_crash() -> None:
    assert code_of(DOC[: len(DOC) // 3]) in {"UNREADABLE_DOCUMENT", "NOT_A_WORD_FILE"}
    corrupt = bytearray(DOC)
    corrupt[48:52] = b"\xff\xff\xff\x7f"  # the directory's first sector points nowhere
    assert code_of(bytes(corrupt)) in {"UNREADABLE_DOCUMENT", "NOT_A_WORD_FILE"}


def test_a_password_protected_document_says_so() -> None:
    start = DOC.find(b"\xec\xa5")  # the Word header marker, at the start of the WordDocument stream
    assert start > 0
    locked = bytearray(DOC)
    flags_at = start + 0x0A
    locked[flags_at : flags_at + 2] = (
        int.from_bytes(locked[flags_at : flags_at + 2], "little") | 0x0100
    ).to_bytes(2, "little")
    assert code_of(bytes(locked)) == "PASSWORD_PROTECTED"


def test_the_converter_profile_turns_macros_and_link_updates_off() -> None:
    settings = legacy.profile_settings()
    assert 'oor:name="MacroSecurityLevel"' in settings and "<value>3</value>" in settings
    assert 'oor:name="DisableMacrosExecution"' in settings and "<value>true</value>" in settings
    assert 'oor:path="/org.openoffice.Office.Writer/Content/Update"' in settings
    assert 'oor:name="Link"' in settings and "<value>2</value>" in settings  # never update


def test_without_libreoffice_the_conversion_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SOFFICE_BIN", "/nonexistent/soffice")
    monkeypatch.setenv("PATH", "/nonexistent")
    with pytest.raises(RenderError) as raised:
        legacy.convert_to_pdf(DOC)
    assert raised.value.code == "DOC_CONVERSION_UNAVAILABLE"


class _Recorder:
    """Stands in for ``subprocess.Popen`` to see exactly how LibreOffice would be started."""

    calls: list[dict[str, Any]] = []  # noqa: RUF012 - a test double

    def __init__(self, command: list[str], **kwargs: Any) -> None:
        type(self).calls.append({"command": command, **kwargs})
        self.pid, self.returncode = 0, 1

    def wait(self, timeout: float | None = None) -> int:
        return 1


@needs_linux_process_controls
def test_libreoffice_starts_with_a_fixed_command_and_none_of_our_secrets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SOFFICE_BIN", "/usr/bin/true")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "do-not-leak")
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pw@host/db")
    monkeypatch.setattr(legacy.subprocess, "Popen", _Recorder)
    monkeypatch.setattr(legacy.os, "killpg", lambda *_: None)
    with pytest.raises(RenderError):
        legacy.convert_to_pdf(DOC)
    (call,) = _Recorder.calls
    command = [str(part) for part in call["command"]]
    assert command[0] == "/usr/bin/true" and "--headless" in command and "--norestore" in command
    assert any(part.startswith("-env:UserInstallation=file://") for part in command)
    assert command[-1].endswith("/input.doc")  # a fixed name: the upload's own name is never used
    assert set(call["env"]) == {"PATH", "HOME", "TMPDIR", "LANG", "SAL_USE_VCLPLUGIN"}
    assert "do-not-leak" not in str(call) and "postgresql://" not in str(call)
    assert call["start_new_session"] is True and call["stdin"] == subprocess.DEVNULL
    assert call["stdout"] == subprocess.DEVNULL  # nothing the document says is ever logged


@needs_libreoffice
def test_a_word_document_becomes_a_pdf_with_its_text() -> None:
    produced = legacy.convert_to_pdf(DOC)
    assert produced.startswith(b"%PDF-")
    document = pdf.open_pdf(produced)
    pages = list(pdf.render_pages(document, skip=set(), deadline=time.monotonic() + 60))
    text = " ".join(page.text or "" for page in pages)
    assert "Old Paper" in text and "What is 2 plus 3?" in text and "A ball falls" in text


@needs_libreoffice
def test_a_conversion_that_takes_too_long_is_killed_with_everything_it_started() -> None:
    with pytest.raises(RenderError) as raised:
        legacy.convert_to_pdf(DOC, seconds=0.05)
    assert raised.value.code == "DOC_CONVERSION_TIMEOUT"
    time.sleep(0.5)
    left = subprocess.run(
        ["pgrep", "-f", "qbank-doc-"],  # noqa: S607
        capture_output=True,
        check=False,
    )
    assert left.returncode != 0  # no soffice process of ours is still running


@needs_libreoffice
def test_nothing_is_left_behind_after_a_conversion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    import tempfile

    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    legacy.convert_to_pdf(DOC)
    assert list(tmp_path.iterdir()) == []
