"""J-01: how a printed or Word test paper lays out pictures, matching lists and page starts."""

import io
import zipfile
from uuid import UUID, uuid4

from qbank.modules.questions import paper
from qbank.modules.quicktests import word


def test_a_large_picture_is_shown_at_half_size_inside_its_box() -> None:
    assert paper.display_size(800, 400, paper.WIDE) == (400, 200)
    assert paper.display_size(800, 400, paper.NARROW) == (280, 140)  # an option: a smaller box
    assert paper.display_size(600, 3000, paper.WIDE) == (52, 260)  # a tall one never fills pages


def test_a_small_picture_keeps_its_size() -> None:
    # A symbol or a short formula stored as a picture would be unreadable at half size.
    assert paper.display_size(35, 23, paper.WIDE) == (35, 23)
    assert paper.display_size(400, 100, paper.WIDE) == (240, 60)


def test_pictures_carry_their_display_size_and_options_use_the_smaller_box() -> None:
    stem, option = uuid4(), uuid4()
    content = {
        "stem": [{"kind": "image", "asset_id": str(stem), "alt_text": "a graph"}],
        "options": [
            {"id": "A", "content": [{"kind": "image", "asset_id": str(option), "alt_text": "g"}]}
        ],
    }
    sizes: dict[UUID, tuple[int, int]] = {stem: (800, 400), option: (800, 400)}

    html = paper._question(
        1,
        content,
        paper.PaperItem(uuid4(), 4, -1),
        lambda _: ("image/png", b"x"),
        lambda asset_id, box: paper.display_size(*sizes[asset_id], box),
    )

    assert 'alt="a graph" width="400" height="200">' in html
    assert 'alt="g" width="280" height="140">' in html


def test_matching_lists_are_named_and_each_entry_keeps_its_content_together() -> None:
    def entry(label: str, text: str) -> dict[str, object]:
        return {"id": label, "content": [{"kind": "paragraph", "text": text}]}

    content = {
        "stem": [{"kind": "paragraph", "text": "Match the invented things."}],
        "left": [entry("A", "Apple")],
        "right": [entry("P", "Pear")],
    }

    html = paper._question(
        1, content, paper.PaperItem(uuid4(), 4, -1), lambda _: ("image/png", b"")
    )

    assert html.index("List I</b>") < html.index("Apple") < html.index("List II</b>")
    assert html.index("List II</b>") < html.index("Pear")
    # The label and one box holding everything, so several blocks stack instead of sitting abreast.
    assert "<div><p><b>(A)</b></p><div><p>Apple</p></div></div>" in html


def test_the_word_file_starts_the_answer_key_on_a_new_page() -> None:
    page = (
        "<!DOCTYPE html>\n<html><body><h1>Paper</h1><p>Q1</p>"
        "<section><h1>Answer key</h1><table><tr><td>1</td></tr></table></section></body></html>"
    )

    with zipfile.ZipFile(io.BytesIO(word.to_docx(page))) as docx:
        body = docx.read("word/document.xml").decode()

    assert body.count("<w:pageBreakBefore />") == 1  # not before the paper's own title
    assert body.index("Paper") < body.index("<w:pageBreakBefore />") < body.index("Answer key")
