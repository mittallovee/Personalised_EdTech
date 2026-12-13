"""Old Word files (``.doc``): checked, then turned into a PDF by LibreOffice (M9 9b, ADR-0028).

This runs only in the sandboxed worker (threat model §6, U19 to U27). Two steps, both bounded:

1. ``check_word_document`` reads the compound file's directory (no LibreOffice) and says whether it
   really holds a Word document: old Excel, PowerPoint and Outlook files share the same eight first
   bytes, and a password-protected document is refused with its own reason.
2. ``convert_to_pdf`` runs LibreOffice headless on a copy of the bytes under a fixed name, with a
   **fresh, empty profile made here** that switches macros and link updates off, no network (the
   sandbox has none), a wall-clock kill of the whole process group, and CPU and output-size limits.

Nothing from the file chooses a path, a command or a setting: the file is written as ``input.doc``
in a folder made for this one run, and the folder is removed afterwards.

The worker is a Linux container. On Windows (a developer's PC) this module can be imported but
never converts: the limits in step 2 do not exist there.
"""

import contextlib
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

import olefile

from qbank.modules.ingestion.render.errors import RenderError
from qbank.modules.ingestion.render.limits import CONVERT_SECONDS, MAX_CONVERTED_PDF_BYTES

if sys.platform != "win32":
    import resource

_COMPOUND_FILE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"  # the first eight bytes of the container
_ENCRYPTED_FLAG = 0x0100  # in the flags word of a Word file's header (fEncrypted)
_FLAGS_AT = 0x0A

# A new profile for every run: nothing an earlier file left behind is read, and these two settings
# are the only ones that matter: never run a macro, and never update links.
_PROFILE = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry"
 xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<item oor:path="/org.openoffice.Office.Common/Security/Scripting">
 <prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop></item>
<item oor:path="/org.openoffice.Office.Common/Security/Scripting">
 <prop oor:name="DisableMacrosExecution" oor:op="fuse"><value>true</value></prop></item>
<item oor:path="/org.openoffice.Office.Writer/Content/Update">
 <prop oor:name="Link" oor:op="fuse"><value>2</value></prop></item>
<item oor:path="/org.openoffice.Office.Common/Misc">
 <prop oor:name="UseOpenCL" oor:op="fuse"><value>false</value></prop></item>
</oor:items>
"""


def profile_settings() -> str:
    """The LibreOffice settings used for every conversion (tests read it to see macros are off)."""
    return _PROFILE


def check_word_document(data: bytes) -> None:
    """Raise ``RenderError`` unless these bytes are a readable, unprotected Word document."""
    if not data.startswith(_COMPOUND_FILE):
        raise RenderError("NOT_A_WORD_FILE")
    try:
        with olefile.OleFileIO(data) as ole:
            if not ole.exists("WordDocument"):
                raise RenderError("NOT_A_WORD_FILE")  # an old spreadsheet, slide show or e-mail
            with ole.openstream("WordDocument") as stream:
                head = stream.read(_FLAGS_AT + 2)
    except RenderError:
        raise
    except Exception:  # a damaged file in a parser: only the kind of fault is reported
        raise RenderError("UNREADABLE_DOCUMENT") from None
    if len(head) < _FLAGS_AT + 2:
        raise RenderError("UNREADABLE_DOCUMENT")
    if int.from_bytes(head[_FLAGS_AT : _FLAGS_AT + 2], "little") & _ENCRYPTED_FLAG:
        raise RenderError("PASSWORD_PROTECTED")


def soffice_path() -> str | None:
    """Where LibreOffice is, or None (the image of the API and worker does not carry it).

    Always None on Windows, so a conversion is never run without its limits.
    """
    if sys.platform == "win32":
        return None
    found = os.environ.get("SOFFICE_BIN") or shutil.which("soffice")
    return found if found and os.access(found, os.X_OK) else None


def _limits() -> None:  # pragma: no cover - runs in the child process, before it starts
    """CPU time and output size of the converter; the container's memory cap is the memory limit."""
    if sys.platform != "win32":
        resource.setrlimit(resource.RLIMIT_CPU, (CONVERT_SECONDS + 15, CONVERT_SECONDS + 15))
        resource.setrlimit(
            resource.RLIMIT_FSIZE, (MAX_CONVERTED_PDF_BYTES * 2, MAX_CONVERTED_PDF_BYTES * 2)
        )
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def convert_to_pdf(data: bytes, *, seconds: float = CONVERT_SECONDS) -> bytes:
    """The PDF LibreOffice makes of a Word document, or ``RenderError`` with a plain code."""
    program = soffice_path()
    if program is None:
        raise RenderError("DOC_CONVERSION_UNAVAILABLE")
    with tempfile.TemporaryDirectory(prefix="qbank-doc-") as work:
        folder = Path(work)
        source, out_dir, profile = folder / "input.doc", folder / "out", folder / "profile"
        out_dir.mkdir()
        (profile / "user").mkdir(parents=True)
        (profile / "user" / "registrymodifications.xcu").write_text(_PROFILE, encoding="utf-8")
        source.write_bytes(data)
        command = [
            program,
            "--headless",
            "--invisible",
            "--norestore",
            "--nolockcheck",
            "--nodefault",
            "--nologo",
            f"-env:UserInstallation={profile.as_uri()}",
            "--convert-to",
            "pdf:writer_pdf_Export",
            "--outdir",
            str(out_dir),
            str(source),
        ]
        env = {
            "PATH": "/usr/bin:/bin",
            "HOME": str(folder),
            "TMPDIR": str(folder),
            "LANG": "C.UTF-8",
            "SAL_USE_VCLPLUGIN": "svp",  # no screen
        }
        process = subprocess.Popen(  # noqa: S603 - fixed arguments, a path we made, no shell
            command,
            env=env,
            cwd=folder,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,  # so the whole group can be killed, helpers included
            preexec_fn=_limits,
        )
        try:
            process.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            _kill(process)
            raise RenderError("DOC_CONVERSION_TIMEOUT") from None
        finally:
            _kill(process)  # a helper may outlive the main process
        produced = out_dir / "input.pdf"
        if process.returncode != 0 or not produced.is_file():
            raise RenderError("DOC_CONVERSION_FAILED")
        if produced.stat().st_size > MAX_CONVERTED_PDF_BYTES:
            raise RenderError("DOCUMENT_TOO_LARGE")
        return produced.read_bytes()


def _kill(process: subprocess.Popen[bytes]) -> None:
    if sys.platform != "win32":
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(process.pid, signal.SIGKILL)
    else:
        process.kill()
    process.wait()
