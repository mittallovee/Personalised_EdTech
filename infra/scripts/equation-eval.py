"""Re-make the equation evaluation (M9 9c, ADR-0029). A developer tool: needs ``pandoc``, which the
product does not. For every line of the corpus, pandoc writes the equation as Word (OMML) and as
MathML; our converter turns each back into LaTeX; the result is written to the fixture file that
``tests/unit/test_mathconv.py`` checks, and a count of "same meaning as the source" is printed
(pandoc reads our LaTeX again and its MathML is compared with the source's).

    cd services/api && uv run python ../../infra/scripts/equation-eval.py [--write]
"""

import io
import json
import re
import subprocess  # noqa: S404 - runs pandoc, fixed arguments
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET  # nosec B405 - our own pandoc output

from qbank.core.mathconv import Unsupported, mathml_to_latex, omml_to_latex

ROOT = Path(__file__).resolve().parents[2] / "services" / "api" / "tests" / "fixtures" / "equations"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"


def pandoc(args: list[str], text: str) -> bytes:
    return subprocess.run(  # noqa: S603, S607
        ["pandoc", *args], input=text.encode(), capture_output=True, check=True
    ).stdout


def mathml_of(latex: str) -> str:
    out = pandoc(["-f", "markdown", "-t", "html", "--mathml"], f"${latex}$").decode()
    found = re.search(r"<math.*?</math>", out, re.S)
    assert found
    return re.sub(r"<annotation.*?</annotation>", "", found.group(0), flags=re.S)


def omml_of(latex: str) -> str:
    data = pandoc(["-f", "markdown", "-t", "docx"], f"${latex}$")
    root = ET.fromstring(zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml"))  # noqa: S314
    node = root.find(f".//{M}oMath")
    assert node is not None
    return ET.tostring(node, encoding="unicode")


def canon(mml: str) -> str:
    mml = re.sub(r'\s+xmlns="[^"]+"', "", mml)
    mml = re.sub(r'\s+(display|form|stretchy|fence|separator|accent|lspace|rspace)="[^"]*"', "", mml)
    mml = re.sub(r"<mrow>\s*(<m[a-z]+>.*?</m[a-z]+>)\s*</mrow>", r"\1", mml)
    return re.sub(r"\s+", "", mml)


def convert(kind: str, text: str) -> str:
    try:
        if kind == "omml":
            return omml_to_latex(ET.fromstring(text))  # noqa: S314
        return mathml_to_latex(text)
    except Unsupported as why:
        return f"UNSUPPORTED: {why}"


def main() -> None:
    sources = (ROOT / "corpus.txt").read_text(encoding="utf-8").splitlines()
    rows, same = [], {"omml": 0, "mathml": 0}
    for source in sources:
        row = {"source": source, "omml": omml_of(source), "mathml": mathml_of(source)}
        for kind in ("omml", "mathml"):
            row[f"{kind}_latex"] = result = convert(kind, row[kind])
            if not result.startswith("UNSUPPORTED"):
                same[kind] += canon(mathml_of(result)) == canon(mathml_of(source))
        rows.append(row)
    for kind in ("omml", "mathml"):
        unsupported = sum(r[f"{kind}_latex"].startswith("UNSUPPORTED") for r in rows)
        print(f"{kind}: {len(rows)} equations, {unsupported} unsupported, "
              f"{same[kind]} identical in meaning and shape after a round trip")
    if "--write" in sys.argv:
        (ROOT / "corpus.json").write_text(
            json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()
