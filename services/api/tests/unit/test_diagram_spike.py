"""T102: the diagram spike runs on made-up model answers, keeps the judge blind and the key out."""

import csv
import json
from decimal import Decimal
from pathlib import Path
from typing import Any, get_args

import pytest

from qbank import cli
from qbank.modules.ai.diagrams import shapes, spike
from qbank.modules.ai.names import Provider
from qbank.modules.ai.providers.base import (
    ModelInfo,
    ProviderError,
    ProviderErrorKind,
    StructuredRequest,
    StructuredResult,
)

KEY = "sk-test-never-shown-0123456789"
SHAPES = json.dumps(
    {"width": 200, "height": 150, "shapes": [{"type": "line", "start": [10, 10], "end": [90, 90]}]}
)
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="150"><line x2="9" y2="9"/></svg>'


class Fake:
    """Answers every request; the second circuit fails at the provider, the third is refused."""

    name = Provider.OPENAI

    def __init__(self) -> None:
        self.asked: list[StructuredRequest] = []

    def list_models(self, api_key: str) -> list[ModelInfo]:
        return []

    def generate_structured(self, api_key: str, request: StructuredRequest) -> StructuredResult:
        assert api_key == KEY
        self.asked.append(request)
        if "R1 and R2 in parallel" in request.user:
            raise ProviderError(ProviderErrorKind.TIMEOUT)
        text = SHAPES if request.schema_name == "diagram_shapes" else SVG
        if "Wheatstone" in request.user:
            text = "<script>do not repeat me</script>"
        return StructuredResult(data={"drawing": text}, tokens_in=100, tokens_out=200)


def run(tmp_path: Path, fake: Fake) -> list[str]:
    said: list[str] = []
    spike.run(fake, KEY, "m-1", tmp_path, prices=(Decimal(2), Decimal(8)), say=said.append)
    return said


def test_every_request_is_asked_both_ways(tmp_path: Path) -> None:
    fake = Fake()
    said = run(tmp_path, fake)
    # 15 requests, two ways. One fails at the provider and one is refused, both ways.
    assert len(fake.asked) == 30
    assert len(list((tmp_path / "pictures").glob("*.png"))) == 30 - 4  # two failures, both ways
    assert any("US$0.0504" in line for line in said)  # 28 answers of 100 in and 200 out
    assert {r.schema_name for r in fake.asked} == {"diagram_shapes", "diagram_svg"}


def test_a_change_sends_the_earlier_drawing_and_the_scan_sends_a_picture(tmp_path: Path) -> None:
    fake = Fake()
    run(tmp_path, fake)
    changed = [r for r in fake.asked if "45 degrees instead of 30" in r.user]
    assert len(changed) == 2 and all(SHAPES in r.user or SVG in r.user for r in changed)
    scanned = [r for r in fake.asked if "hand drawing" in r.user]
    assert len(scanned) == 2 and all(r.images[0].startswith(b"\xff\xd8") for r in scanned)
    assert not any(r.images for r in fake.asked if r not in scanned)


def test_the_page_does_not_say_which_way_drew_what_and_no_file_holds_the_key(
    tmp_path: Path,
) -> None:
    said = run(tmp_path, Fake())
    page = (tmp_path / "judge.html").read_text(encoding="utf-8")
    assert "fbd-1-A.png" in page and "fbd-1-B.png" in page
    for word in ("shapes", "SVG", "svg", "do not repeat me", "<script"):
        assert word not in page
    for path in tmp_path.rglob("*"):
        if path.is_file():
            assert KEY.encode() not in path.read_bytes(), path
    assert not any(KEY in line for line in said)
    assert not list(tmp_path.rglob("*.svg"))  # what a model wrote is never a file a browser opens


def test_marks_are_counted_for_each_way_and_the_pass_mark_applied(tmp_path: Path) -> None:
    run(tmp_path, Fake())
    key = json.loads((tmp_path / "key.json").read_text(encoding="utf-8"))
    sheet = tmp_path / "scores.csv"
    with sheet.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:  # the judge likes everything one way and nothing the other
        if row["usable"] == "":
            good = key[f"{row['request']}-{row['picture']}"] == "shapes"
            row["usable"], row["wrong"] = ("small", "no") if good else ("no", "yes")
    with sheet.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    result = spike.score(tmp_path)
    assert result[0] == "shapes: 10 of 12 new figures usable, 0 physically wrong: PASSES (needs 9)"
    assert result[1].startswith("svg: 0 of 12 new figures usable")
    assert result[1].endswith("does not pass (needs 9)")


def test_unmarked_pictures_stop_the_count(tmp_path: Path) -> None:
    run(tmp_path, Fake())
    with pytest.raises(spike.SpikeError, match="not marked"):
        spike.score(tmp_path)


def test_the_instructions_name_every_shape_and_their_example_is_accepted() -> None:
    union = get_args(get_args(shapes.Shape)[0])
    for model in union:
        name = get_args(model.model_fields["type"].annotation)[0]
        assert f'"{name}"' in spike.SHAPE_INSTRUCTIONS, name
    shapes.parse_drawing(json.loads(spike.EXAMPLE))


def test_the_command_only_estimates_until_told_to_go(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = Fake()
    monkeypatch.setattr(cli, "provider_for", lambda provider: fake)
    monkeypatch.setenv("QBANK_SPIKE_API_KEY", KEY)
    command: list[Any] = ["diagram-spike", "--provider", "openai", "--model", "m-1"]
    command += ["--out", str(tmp_path / "out"), "--price-in", "2", "--price-out", "8"]
    assert cli.main(command) == 0
    output = capsys.readouterr().out
    assert "30 calls" in output and "at most about US$" in output and "--yes" in output
    assert fake.asked == [] and not (tmp_path / "out").exists()
    assert cli.main([*command, "--yes"]) == 0
    assert len(fake.asked) == 30 and (tmp_path / "out" / "judge.html").exists()
    monkeypatch.delenv("QBANK_SPIKE_API_KEY")
    assert cli.main(command) == 2
    assert KEY not in capsys.readouterr().out
