"""M15 15e (ADR-0038). A Word copy of a paper: the print page, turned into ``.docx`` by pandoc.

Pandoc runs with ``--sandbox``: it reads no file and opens no connection, so all it needs must be
inside the page (equations as MathML, pictures as ``data:`` images, as the print page has them).
"""

import io
import re
import subprocess
import unicodedata
import zipfile

import pypandoc  # type: ignore[import-untyped]

from qbank.core.errors import AppError

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
TIMEOUT_SECONDS = 60
_HEADING = b'<w:pStyle w:val="Heading1" />'


class WordUnavailable(AppError):
    status_code = 503
    code = "WORD_UNAVAILABLE"


def to_docx(page: str) -> bytes:
    """The ``.docx`` for one print page. Refuses (503) when pandoc fails or takes too long."""
    try:
        done = subprocess.run(  # noqa: S603  (the arguments are fixed; the page goes in on stdin)
            [pypandoc.get_pandoc_path(), "--sandbox", "-f", "html", "-t", "docx", "-o", "-"],
            input=page.encode("utf-8"),
            capture_output=True,
            timeout=TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise WordUnavailable("The Word file could not be made just now. Try again.") from exc
    if done.returncode != 0 or not done.stdout.startswith(b"PK"):
        raise WordUnavailable("The Word file could not be made just now. Try again.")
    return _with_page_breaks(done.stdout)


def _with_page_breaks(made: bytes) -> bytes:
    """Every top heading after the first (the answer key) starts a new page: pandoc drops the
    print page's ``break-before``, so the key would follow the last question on the same page."""
    out = io.BytesIO()
    with (
        zipfile.ZipFile(io.BytesIO(made)) as source,
        zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as copy,
    ):
        for entry in source.infolist():
            data = source.read(entry)
            if entry.filename == "word/document.xml" and _HEADING in data:
                first, *rest = data.split(_HEADING)
                after = _HEADING + b"<w:pageBreakBefore />"
                data = first + _HEADING + after.join(rest)
            copy.writestr(entry, data)
    return out.getvalue()


def file_name(name: str, suffix: str) -> str:
    """A safe ASCII file name ("Mock 1: Physics", "paper" -> "Mock-1-Physics-paper.docx")."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    words = re.sub(r"[^A-Za-z0-9]+", "-", plain).strip("-")[:60] or "test"
    return f"{words}-{suffix}.docx"
