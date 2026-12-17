"""Editable J-01 exports from an immutable paper snapshot, without HTML or external assets."""

import re
from collections.abc import Callable
from io import BytesIO
from typing import Any, Literal
from uuid import UUID
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile

from defusedxml.ElementTree import fromstring
from PIL import Image

from qbank.core.errors import ValidationFailed
from qbank.core.latexmathml import UnsupportedLatex, latex_to_mathml
from qbank.modules.papers.schemas import PaperVersionOut

WORD_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
Layout = Literal["student", "key", "worked"]
Picture = Callable[[UUID], tuple[str, bytes]]
_NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
}
_RELS = "http://schemas.openxmlformats.org/package/2006/relationships"
_TYPES = "http://schemas.openxmlformats.org/package/2006/content-types"
_XML = "{http://www.w3.org/XML/1998/namespace}"
_MAX_MEDIA_BYTES = 24_000_000
_BAD_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
_LABELS = "ABCDEFGHIJ"

for prefix, namespace in _NS.items():
    ElementTree.register_namespace(prefix, namespace)


def _clean(text: object) -> str:
    return _BAD_XML.sub("\ufffd", str(text))


def _tag(name: str) -> str:
    prefix, key = name.split(":", 1)
    return f"{{{_NS[prefix]}}}{key}"


def _add(parent: ElementTree.Element, name: str, /, **attrs: object) -> ElementTree.Element:
    return ElementTree.SubElement(
        parent, _tag(name), {(_tag(k) if ":" in k else k): _clean(v) for k, v in attrs.items()}
    )


def _text(parent: ElementTree.Element, text: object, *, bold: bool = False, size: int = 0) -> None:
    run = _add(parent, "w:r")
    if bold or size:
        props = _add(run, "w:rPr")
        if bold:
            _add(props, "w:b")
        if size:
            _add(props, "w:sz", **{"w:val": size})
    for i, line in enumerate(_clean(text).split("\n")):
        if i:
            _add(run, "w:br")
        space = _add(run, "w:t")
        space.set(f"{_XML}space", "preserve")
        space.text = line


def _paragraph(
    parent: ElementTree.Element, text: object = "", *, heading: int = 0, bold: bool = False
) -> ElementTree.Element:
    paragraph = _add(parent, "w:p")
    if heading:
        props = _add(paragraph, "w:pPr")
        _add(props, "w:keepNext")
        _add(props, "w:outlineLvl", **{"w:val": heading - 1})
        fonts = _add(props, "w:rPr")
        _add(fonts, "w:sz", **{"w:val": {1: 38, 2: 30, 3: 25}[heading]})
        _add(fonts, "w:b")
    if text:
        _text(
            paragraph, text, bold=bold or bool(heading), size={1: 38, 2: 30, 3: 25}.get(heading, 0)
        )
    return paragraph


_STYLE = {"normal": "p", "bold": "b", "italic": "i", "bold-italic": "bi"}


def _math_run(parent: ElementTree.Element, text: str, style: str | None) -> None:
    run = _add(parent, "m:r")
    if style:
        _add(_add(run, "m:rPr"), "m:sty", **{"m:val": style})
    chars = _add(run, "m:t")
    chars.set(f"{_XML}space", "preserve")
    chars.text = _clean(text)


def _omml(parent: ElementTree.Element, node: ElementTree.Element, style: str | None = None) -> None:
    kind = node.tag.rsplit("}", 1)[-1]
    variant = node.get("mathvariant")
    if variant:
        if variant not in _STYLE:
            raise UnsupportedLatex(variant)
        style = _STYLE[variant]
    if kind in {"math", "mrow", "mstyle"}:
        for child in node:
            _omml(parent, child, style)
    elif kind in {"mi", "mn", "mo", "mtext", "mspace"}:
        run_style = style or ("p" if kind in {"mn", "mo", "mtext", "mspace"} else None)
        _math_run(parent, node.text or (" " if kind == "mspace" else ""), run_style)
    elif kind in {"msqrt", "mroot"}:
        item = _add(parent, "m:rad")
        if kind == "msqrt":
            props = _add(item, "m:radPr")
            _add(props, "m:degHide", **{"m:val": "1"})
        degree = _add(item, "m:deg")
        if kind == "mroot":
            _omml(degree, node[1], style)
        body = _add(item, "m:e")
        for child in list(node)[:1] if kind == "mroot" else node:
            _omml(body, child, style)
    else:
        structures = {
            "mfrac": ("m:f", "m:num", "m:den"),
            "msub": ("m:sSub", "m:e", "m:sub"),
            "msup": ("m:sSup", "m:e", "m:sup"),
            "msubsup": ("m:sSubSup", "m:e", "m:sub", "m:sup"),
            "munder": ("m:limLow", "m:e", "m:lim"),
            "mover": ("m:limUpp", "m:e", "m:lim"),
        }
        if kind not in structures:
            raise UnsupportedLatex(kind)
        element, *parts = structures[kind]
        item = _add(parent, element)
        for part, child in zip(parts, node, strict=True):
            _omml(_add(item, part), child, style)


def _equation(parent: ElementTree.Element, latex: str) -> None:
    # First write to a temporary node so unsupported equations never leave partial math.
    equation = ElementTree.Element(_tag("m:oMath"))
    try:
        _omml(equation, fromstring(latex_to_mathml(latex)))
    except UnsupportedLatex, ElementTree.ParseError, RecursionError, ValueError:
        _text(parent, f"[Equation in LaTeX: {latex}]", bold=True)
    else:
        parent.append(equation)


def _inline(parent: ElementTree.Element, value: str) -> None:
    plain: list[str] = []
    i = 0
    while i < len(value):
        pair = value[i : i + 2]
        if pair == "\\\\":
            plain.append("\\")
            i += 2
        elif pair == "\\(":
            end = i + 2
            while end < len(value) and value[end : end + 2] != "\\)":
                end += 2 if value[end : end + 2] == "\\\\" else 1
            if end == len(value):
                plain.append(value[i:])
                break
            _text(parent, "".join(plain))
            plain.clear()
            _equation(parent, value[i + 2 : end])
            i = end + 2
        else:
            plain.append(value[i])
            i += 1
    if plain:
        _text(parent, "".join(plain))


class _Document:
    def __init__(self, picture: Picture) -> None:
        self.root = ElementTree.Element(_tag("w:document"))
        self.body = _add(self.root, "w:body")
        self.picture = picture
        self.media: dict[UUID, tuple[str, bytes, int, int]] = {}
        self.media_bytes = 0
        self.drawings = 0

    def image(self, parent: ElementTree.Element, block: dict[str, Any]) -> None:
        asset_id = UUID(block["asset_id"])
        if asset_id not in self.media:
            mime, data = self.picture(asset_id)
            if self.media_bytes + len(data) > _MAX_MEDIA_BYTES:
                raise ValidationFailed(
                    "This paper has too many image bytes for Word export.", code="EXPORT_TOO_LARGE"
                )
            with Image.open(BytesIO(data)) as image:
                width, height = image.size
                if mime not in {"image/jpeg", "image/png"}:
                    png = BytesIO()
                    # Resize as we convert Word-unsupported WebP.
                    image.thumbnail((1600, 1600))
                    image.convert("RGBA").save(png, format="PNG")
                    data, mime = png.getvalue(), "image/png"
            self.media_bytes += len(data)
            if self.media_bytes > _MAX_MEDIA_BYTES:
                raise ValidationFailed(
                    "This paper has too many image bytes for Word export.", code="EXPORT_TOO_LARGE"
                )
            ext = "jpg" if mime == "image/jpeg" else "png"
            self.media[asset_id] = (ext, data, width, height)
        _, _, width, height = self.media[asset_id]
        scale = min(5500000 / width, 4300000 / height, 9525)
        size = {"cx": max(1, int(width * scale)), "cy": max(1, int(height * scale))}
        self.drawings += 1
        run = _add(_paragraph(parent), "w:r")
        inline = _add(_add(run, "w:drawing"), "wp:inline")
        _add(inline, "wp:extent", **size)
        _add(
            inline,
            "wp:docPr",
            id=self.drawings,
            name=f"Figure {self.drawings}",
            descr=block.get("alt_text") or "",
        )
        graph = _add(_add(inline, "a:graphic"), "a:graphicData", uri=_NS["pic"])
        picture = _add(graph, "pic:pic")
        nv = _add(picture, "pic:nvPicPr")
        _add(nv, "pic:cNvPr", id=0, name=f"Figure {self.drawings}")
        _add(nv, "pic:cNvPicPr")
        fill = _add(picture, "pic:blipFill")
        _add(fill, "a:blip", **{"r:embed": f"image-{asset_id}"})
        _add(_add(fill, "a:stretch"), "a:fillRect")
        shape = _add(picture, "pic:spPr")
        transform = _add(shape, "a:xfrm")
        _add(transform, "a:off", x=0, y=0)
        _add(transform, "a:ext", **size)
        _add(_add(shape, "a:prstGeom", prst="rect"), "a:avLst")
        if block.get("caption"):
            _paragraph(parent, block["caption"])

    def blocks(self, parent: ElementTree.Element, value: object) -> None:
        for block in value if isinstance(value, list) else []:
            kind = block.get("kind")
            if kind == "paragraph":
                _inline(_paragraph(parent), block["text"])
            elif kind == "equation":
                _equation(_paragraph(parent), block["source"])
            elif kind == "image":
                self.image(parent, block)
            elif kind == "table":
                table = _add(parent, "w:tbl")
                grid = _add(table, "w:tblGrid")
                width = max(map(len, block["rows"]), default=1)
                props = _add(table, "w:tblPr")
                table.remove(props)
                table.insert(0, props)
                borders = _add(props, "w:tblBorders")
                for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
                    _add(borders, f"w:{edge}", **{"w:val": "single", "w:sz": 4})
                for _ in range(width):
                    _add(grid, "w:gridCol", **{"w:w": 9000 // width})
                for row in block["rows"]:
                    tr = _add(table, "w:tr")
                    for cell in row:
                        td = _add(tr, "w:tc")
                        self.blocks(td, cell)
                        if not len(td) or td[-1].tag != _tag("w:p"):
                            _paragraph(td)
            elif kind == "list":
                for i, item in enumerate(block["items"], start=1):
                    marker = f"{i}. " if block.get("ordered") else "• "
                    if item and item[0].get("kind") == "paragraph":
                        self.blocks(
                            parent,
                            [
                                {**item[0], "text": marker + item[0]["text"]},
                                *item[1:],
                            ],
                        )
                    else:
                        self.blocks(parent, [{"kind": "paragraph", "text": marker}, *item])
            else:
                raise ValidationFailed(
                    "This paper contains an unsupported block.", code="EXPORT_REFUSED"
                )

    def zip(self) -> bytes:
        section = _add(self.body, "w:sectPr")
        _add(section, "w:pgSz", **{"w:w": 11906, "w:h": 16838})
        types = ElementTree.Element("Types", xmlns=_TYPES)
        for ext, mime in (
            ("xml", "application/xml"),
            ("rels", "application/vnd.openxmlformats-package.relationships+xml"),
            ("png", "image/png"),
            ("jpg", "image/jpeg"),
        ):
            ElementTree.SubElement(types, "Default", Extension=ext, ContentType=mime)
        ElementTree.SubElement(
            types,
            "Override",
            PartName="/word/document.xml",
            ContentType=f"{WORD_TYPE.rsplit('.', 1)[0]}.document.main+xml",
        )
        package = ElementTree.Element("Relationships", xmlns=_RELS)
        ElementTree.SubElement(
            package,
            "Relationship",
            Id="rId1",
            Target="word/document.xml",
            Type=f"{_NS['r']}/officeDocument",
        )
        images = ElementTree.Element("Relationships", xmlns=_RELS)
        out = BytesIO()
        with ZipFile(out, "w", ZIP_DEFLATED) as archive:
            for asset, (ext, data, _, _) in self.media.items():
                path = f"media/{asset}.{ext}"
                archive.writestr(f"word/{path}", data)
                ElementTree.SubElement(
                    images,
                    "Relationship",
                    Id=f"image-{asset}",
                    Target=path,
                    Type=f"{_NS['r']}/image",
                )
            for path, xml in (
                ("[Content_Types].xml", types),
                ("_rels/.rels", package),
                ("word/document.xml", self.root),
                ("word/_rels/document.xml.rels", images),
            ):
                archive.writestr(
                    path, ElementTree.tostring(xml, encoding="utf-8", xml_declaration=True)
                )
        return out.getvalue()


def _answer(content: dict[str, Any]) -> str:
    answer = content.get("answer") or {}
    if "option_id" in answer or "option_ids" in answer:
        ids = answer.get("option_ids") or [answer.get("option_id")]
        return ", ".join(
            _LABELS[i] for i, option in enumerate(content.get("options", [])) if option["id"] in ids
        )
    if answer.get("mode") == "range":
        return f"{answer['lower']} to {answer['upper']}"
    return str(answer.get("value", ""))


def word_export(paper: PaperVersionOut, layout: Layout, picture: Picture) -> bytes:
    doc = _Document(picture)
    _paragraph(doc.body, paper.snapshot.title, heading=1)
    _paragraph(doc.body, f"Version {paper.number} · Maximum marks: {paper.snapshot.max_marks}")
    if layout != "student":
        _paragraph(doc.body, "Answer key" if layout == "key" else "Worked solutions", bold=True)
    number = 0
    for section in paper.snapshot.sections:
        _paragraph(doc.body, section.title, heading=2)
        _paragraph(
            doc.body,
            f"Correct: +{section.correct_marks} · Incorrect: {section.incorrect_marks}"
            " · Unanswered: 0",
        )
        _paragraph(doc.body, section.instructions)
        last_passage = None
        for q in section.questions:
            number += 1
            if q.passage and q.passage_revision_id != last_passage:
                _paragraph(doc.body, q.passage.get("title") or "Passage", heading=3)
                doc.blocks(doc.body, q.passage.get("body"))
            last_passage = q.passage_revision_id
            _paragraph(doc.body, f"Question {number}", heading=3)
            content = q.content
            doc.blocks(doc.body, content.get("stem"))
            for key, name in (("assertion", "Assertion"), ("reason", "Reason")):
                if content.get(key):
                    _paragraph(doc.body, name, bold=True)
                    doc.blocks(doc.body, content[key])
            left, right = {}, {}
            for field, name, labels in (
                ("statements", "Statement ", tuple(str(i) for i in range(1, 11))),
                ("left", "List I · ", tuple("PQRSTUVWXY")),
                ("right", "List II · ", tuple(str(i) for i in range(1, 11))),
                ("options", "", tuple(_LABELS)),
            ):
                for label, entry in zip(labels, content.get(field) or [], strict=False):
                    _paragraph(doc.body, f"{name}{label}.", bold=True)
                    if field == "left":
                        left[entry["id"]] = label
                    if field == "right":
                        right[entry["id"]] = label
                    if "mapping" in entry:
                        mapping = [
                            f"{left[key]} → {', '.join(right[r] for r in values)}"
                            for key, values in entry["mapping"].items()
                        ]
                        _paragraph(doc.body, "; ".join(mapping))
                    doc.blocks(doc.body, entry.get("content"))
            if layout != "student":
                _paragraph(doc.body, f"Answer: {_answer(content)}", bold=True)
            if layout == "worked":
                doc.blocks(doc.body, content.get("solution"))
    return doc.zip()
