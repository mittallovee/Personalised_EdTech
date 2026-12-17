from datetime import UTC, datetime
from io import BytesIO
from uuid import UUID
from zipfile import ZipFile

from defusedxml.ElementTree import fromstring
from PIL import Image

from qbank.modules.papers.schemas import PaperVersionOut
from qbank.modules.papers.word import word_export

_IMAGE = UUID(int=7)
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"


def paper() -> PaperVersionOut:
    q = {
        "master_id": UUID(int=2),
        "version_id": UUID(int=3),
        "revision_id": UUID(int=4),
        "code": "Q1",
        "content_hash": "c" * 64,
        "content": {
            "question_type": "SCQ",
            "stem": [
                {"kind": "paragraph", "text": r"Find \(\frac{x_0}{2}\) <&>."},
                {"kind": "equation", "source": r"\unsupported{ab}"},
                {"kind": "image", "asset_id": str(_IMAGE), "alt_text": "A & B"},
                {"kind": "table", "rows": [[[{"kind": "paragraph", "text": "cell one"}]]]},
            ],
            "options": [
                {"id": "not-the-letter-b", "content": [{"kind": "paragraph", "text": "Option 1"}]},
                {"id": "not-the-letter-a", "content": [{"kind": "paragraph", "text": "Option 2"}]},
            ],
            "answer": {"option_id": "not-the-letter-a"},
            "solution": [{"kind": "paragraph", "text": "SOLUTION_SENTINEL"}],
        },
        "passage_revision_id": UUID(int=5),
        "passage": {"title": "Passage title", "body": [{"kind": "paragraph", "text": "Context"}]},
    }
    return PaperVersionOut.model_validate(
        {
            "paper_id": UUID(int=1),
            "number": 1,
            "published_at": datetime.now(UTC),
            "hash": "d" * 64,
            "snapshot": {
                "title": "A < B",
                "variant_policy": "ALLOW_ALL",
                "max_marks": 8,
                "sections": [
                    {
                        "title": "First section",
                        "format_policy": "SINGLE_CORRECT",
                        "selection_seed": "",
                        "instructions": "Choose one.",
                        "correct_marks": 4,
                        "incorrect_marks": -1,
                        "questions": [q, {**q, "master_id": UUID(int=6)}],
                    }
                ],
            },
        }
    )


def test_native_word_layouts_are_self_contained_and_student_fields_never_leak() -> None:
    png = BytesIO()
    Image.new("RGB", (4, 2), "white").save(png, format="PNG")
    calls: list[UUID] = []

    def picture(asset_id: UUID) -> tuple[str, bytes]:
        calls.append(asset_id)
        return "image/png", png.getvalue()

    with ZipFile(BytesIO(word_export(paper(), "student", picture))) as archive:
        assert archive.testzip() is None
        assert calls == [_IMAGE]  # repeated diagrams reference one package part
        assert archive.read(f"word/media/{_IMAGE}.png") == png.getvalue()
        assert "TargetMode" not in archive.read("word/_rels/document.xml.rels").decode()
        assert "wordprocessingml.document.main+xml" in archive.read("[Content_Types].xml").decode()
        doc = fromstring(archive.read("word/document.xml"))
        texts = [x.text for x in doc.iter(f"{_W}t")]
        assert texts.count("Passage title") == 1
        assert "Question 2" in texts and "Option 2" in texts and "A < B" in texts
        assert any(t and "Equation in LaTeX:" in t for t in texts)
        assert doc.find(f".//{_M}f") is not None  # an editable Word fraction
        assert doc.find(f".//{_M}sSub") is not None
        assert doc.find(f".//{_W}tbl") is not None
        assert "SOLUTION_SENTINEL" not in texts and "Answer: B" not in texts
    with ZipFile(BytesIO(word_export(paper(), "key", picture))) as archive:
        key = archive.read("word/document.xml")
        assert b"Answer: B" in key
        assert b"SOLUTION_SENTINEL" not in key
    with ZipFile(BytesIO(word_export(paper(), "worked", picture))) as archive:
        worked = archive.read("word/document.xml")
        assert b"Answer: B" in worked and b"SOLUTION_SENTINEL" in worked
