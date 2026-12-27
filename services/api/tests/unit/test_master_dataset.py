"""M14 T5/T6. All examples are invented."""

import json
import sqlite3
import time
from contextlib import closing
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path

import pytest
from sqlalchemy.engine import Engine

from qbank import cli
from qbank.modules.master_dataset.mapping import map_question
from qbank.modules.master_dataset.markdown import convert
from qbank.modules.master_dataset.reader import Asset, SourceQuestion, read_questions
from qbank.modules.master_dataset.report import summarize
from qbank.modules.questions.public import Level, check_key, check_value


def choices(*texts: str) -> str:
    return json.dumps([{"label": str(i), "text_md": t} for i, t in enumerate(texts, 1)])


OPTIONS = choices("red", "blue", "tan", "gold")
TABLE = """Pair these
| Left | Right |
| --- | --- |
| I. one | P. red |
| II. two | S. blue |
| III. three | T. tan |
| IV. four | R. gold |"""
HOSTILE = r"*safe* <script>x</script> $\href{bad}{x}$"
IMAGE_ID = "00000000-0000-4000-8000-000000000001"
EXAMPLES = [
    SourceQuestion("a", "SCQ", HOSTILE, "3", OPTIONS, solution_md="done"),
    SourceQuestion("b", "MCQ", "Choose", "1,3", OPTIONS),
    SourceQuestion("c", "INT", "Count", ""),
    SourceQuestion("d", "NUM", "Measure", "1.234"),
    SourceQuestion("e", "PARA", "Choose", "2", OPTIONS, passage_id="p", passage_text="story"),
    SourceQuestion("f", "MM", TABLE, "1", choices("P S T R", "R T S P", "S P T R", "T P S R")),
    SourceQuestion("g", "STMT", "Check\n1. red\n2. tan", "1", OPTIONS),
    SourceQuestion("h", "AR", "Check\nAssertion: red\nReason: blue", "2", OPTIONS),
    SourceQuestion("i", "SCQ", "garbled", "1", OPTIONS, assets=(Asset("pic", "PRINTED"),)),
    SourceQuestion("j", "PARA", "Oops", "1", choices("a", "a", "")),
    SourceQuestion("k", "MM", "Oops", "1", OPTIONS),
    SourceQuestion(
        "l", "INT", "![](asset:lost)", "7", duplicate_of="a", status="HELD", reasons_json='["odd"]'
    ),
]


def dataset(path: Path) -> Path:
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE questions (
                question_id TEXT PRIMARY KEY, question_type TEXT, stem_md TEXT, correct_answer TEXT,
                options_json TEXT, answer_range TEXT, solution_md TEXT, passage_id TEXT,
                paper_id TEXT, original_qno INT, subject_id TEXT, class_level INT, difficulty INT,
                bloom_level TEXT, est_time_sec INT, calc_intensity TEXT, skills_json TEXT,
                concepts_json TEXT, misconception TEXT, ncert_based INT, exam_relevance TEXT,
                tag_source TEXT, tag_confidence REAL, duplicate_of TEXT
            );
            CREATE TABLE assets (asset_id TEXT PRIMARY KEY, question_id, role, alt_text,
                                 file_path, sort_order INT);
            CREATE TABLE passages (passage_id TEXT PRIMARY KEY, paper_id, text_md);
            CREATE TABLE quality (question_id TEXT PRIMARY KEY, status, reasons_json, notes_json);
            INSERT INTO passages VALUES ('p', 'paper', 'story');
            INSERT INTO assets VALUES ('pic', 'i', 'PRINTED', NULL, NULL, 1);
            INSERT INTO assets VALUES ('extra', 'i', 'STEM', NULL, NULL, 2);
            INSERT INTO quality VALUES ('l', 'HELD', '["odd"]', NULL);
        """)
        db.executemany(
            """INSERT INTO questions
               (question_id, question_type, stem_md, correct_answer, options_json,
                solution_md, passage_id, duplicate_of)
               VALUES (:question_id, :question_type, :stem_md, :correct_answer, :options_json,
                       :solution_md, :passage_id, :duplicate_of)""",
            [asdict(s) for s in reversed(EXAMPLES)],
        )
        db.commit()
    return path


def test_blocks() -> None:
    text = r"**yes** x^2^ k~B~ $a*b$ $$z$$ ![](asset:id)"
    blocks, notes = convert(text, {"id": IMAGE_ID}.get)
    assert blocks[0]["text"] == r"yes \(x^{2}\) \(k_{B}\) \(a*b\)"
    assert blocks[1] == {"kind": "equation", "format": "latex", "source": "z"}
    assert blocks[2]["asset_id"] == IMAGE_ID
    assert "formatting_lost" in notes
    assert convert(HOSTILE, str)[0] == [{"kind": "paragraph", "text": HOSTILE.replace("*", "")}]
    assert convert(TABLE, str)[0][1]["rows"][1][0][0]["text"] == "I. one"
    assert convert("- a\n- b", str)[0][0]["kind"] == "list"


def test_shapes() -> None:
    rows = [map_question(s, lambda _: IMAGE_ID) for s in EXAMPLES]
    for row in [*rows[:3], *rows[4:8]]:
        assert not [f for f in row.findings if f.level == Level.ERROR]
    assert rows[0].content["answer"] == {"option_id": "C"}
    assert rows[1].content["answer"] == {"option_ids": ["A", "C"]}
    assert rows[2].flags["no_answer"]["blocking"]
    assert "answer.basis" not in rows[2].extras
    assert rows[3].content["answer"]["value"] == "1.234"
    assert rows[3].flags["answer_out_of_limits"]["blocking"]
    assert rows[4].extras["src.passage_id"] == "p"
    assert rows[5].content["options"][0]["mapping"]["III"] == ["T"]
    assert len(rows[6].content["statements"]) == 2
    assert rows[7].content["reason"][0]["text"] == "blue"
    assert rows[8].content["stem"][0]["asset_id"] == IMAGE_ID
    assert rows[8].extras["src.text_md"] == "garbled"
    assert rows[9].flags["passage_unlinked"]["blocking"]
    assert rows[10].flags["shape_unparsed"]["blocking"]
    assert "odd" in rows[11].flags["held_by_checker"]["note"]


@pytest.mark.parametrize("key", ["-1", "1000", "bad", "0.2"])
def test_integer_limits(key: str) -> None:
    assert map_question(SourceQuestion("x", "INT", "n", key), str).flags["answer_out_of_limits"]


def test_numerical() -> None:
    src = SourceQuestion("x", "NUM", "n", "5")
    assert map_question(src, str).content["answer"]["value"] == "5.00"
    result = map_question(replace(src, answer_range="4.9-5.111"), str)
    assert result.content["answer"] == {"mode": "range", "lower": "4.90", "upper": "5.111"}
    assert result.flags["answer_out_of_limits"]["blocking"]


@pytest.mark.parametrize("options", [choices("a", "b", "c"), choices("a", "b", "c", "c"), "bad"])
def test_bad_options(options: str) -> None:
    src = replace(EXAMPLES[0], options_json=options)
    assert map_question(src, str).flags["options_issue"]["blocking"]


def test_unparsed() -> None:
    for kind in ("MM", "STMT", "AR"):
        src = SourceQuestion("x", kind, "unclear", "1", OPTIONS)
        assert map_question(src, str).flags["shape_unparsed"]["blocking"]
    assert map_question(EXAMPLES[8], lambda _: None).flags["picture_refused"]["blocking"]


def test_labels() -> None:
    src = replace(
        EXAMPLES[8],
        stem_md="水" * 5000,
        skills_json='["Sky"]',
        exam_relevance="ADV",
        ncert_based=0,
        est_time_sec=10,
        calc_intensity="LOW",
        misconception="round",
    )
    extras = map_question(src, lambda _: IMAGE_ID).extras
    assert extras["src.text_md"].endswith("[truncated]")
    assert extras["exam.level"] == "ADVANCED"
    assert extras["skills"] == ["sky"]
    assert extras["ncert.based"] == "NO"
    assert extras["time.est_s"] == 10
    for key, value in extras.items():
        check_key(key)
        assert check_value(key, value) == value


def test_counts_only() -> None:
    report = summarize([*EXAMPLES, SourceQuestion("z", "private", "secret")])
    assert report["types"]["UNKNOWN"] == 1
    assert report["missing_pictures"] == 1
    assert report["notes"]["tags_unreviewed"] == 13
    assert report["blocking"]["options_issue"] == 1
    assert report["errors"]["NUMERIC_TOO_MANY_DECIMALS"] == 1
    assert "private" not in str(report)
    assert "secret" not in str(report)


def test_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def forbidden(*args: object) -> None:
        pytest.fail("Application database opened")

    monkeypatch.setattr(Engine, "connect", forbidden)
    path = dataset(tmp_path / "sample #1.sqlite")
    before = sha256(path.read_bytes()).digest()
    assert [s.question_id for s in read_questions(path, 2)] == ["a", "b"]
    args = ["load-dataset", "--source", str(path)]
    assert cli.main(args) == 2
    assert "Writing requires --batch" in capsys.readouterr().err
    assert cli.main([*args, "--dry-run", "--json", "--limit", "12"]) == 0
    output = capsys.readouterr().out
    assert "garbled" not in output.replace("text_garbled", "")
    assert "script" not in output and "odd" not in output
    report = json.loads(output)
    assert report["total"] == 12
    assert report["validator_passed"] == 10
    assert report["errors"]["OPTIONS_IDENTICAL"] == 1
    assert report["missing_pictures"] == 1
    assert report["blocking"]["picture_refused"] == report["blocking"]["text_garbled"] == 1
    assert report["notes"]["held_by_checker"] == report["notes"]["possible_duplicate"] == 1
    assert report["notes"]["no_subject"] == report["notes"]["no_class"] == 12
    assert report["notes"]["no_solution"] == 11
    assert report["notes"]["formatting_lost"] == 1
    assert report["rules"]["passage_child"] == 1
    assert cli.main([*args, "--dry-run", "--limit", "1"]) == 0
    assert "total 1\n" in capsys.readouterr().out
    assert sha256(path.read_bytes()).digest() == before


def test_printed_questions_keep_the_key_pointing_at_real_options() -> None:
    bare = replace(EXAMPLES[8], options_json=None, correct_answer="3")
    mapped = map_question(bare, lambda _: IMAGE_ID)
    assert "options_in_picture" in mapped.rules
    assert [o["id"] for o in mapped.content["options"]] == ["A", "B", "C", "D"]
    assert mapped.content["answer"] == {"option_id": "C"}
    assert not any(f.level == Level.ERROR for f in mapped.findings)
    assert mapped.flags["text_garbled"]["blocking"] and "options_issue" not in mapped.flags

    typed = map_question(EXAMPLES[8], lambda _: IMAGE_ID)  # four good typed options stay
    assert "options_in_picture" not in typed.rules
    assert typed.content["options"][1]["content"][0]["text"] == "blue"


def test_lettered_options_and_keys_are_read_like_numbered_ones() -> None:
    lettered = json.dumps([{"label": c, "text_md": t} for c, t in zip("ABCD", "pqrs", strict=True)])
    for key, expect in (("2", "B"), ("B", "B"), ("b", "B")):
        src = SourceQuestion("x", "SCQ", "Choose", key, lettered)
        mapped = map_question(src, str)
        assert mapped.content["answer"] == {"option_id": expect}
        assert "options_issue" not in mapped.flags and "answer_out_of_limits" not in mapped.flags
    multi = map_question(SourceQuestion("y", "MCQ", "Choose", "A,C", lettered), str)
    assert multi.content["answer"] == {"option_ids": ["A", "C"]}


@pytest.mark.parametrize(
    ("source", "text"),
    [
        (r"fill \_\_\_\_ in", "fill ____ in"),
        (r"a \[bracket\] here", "a [bracket] here"),
        (r"cost \$5", "cost $5"),
        (r"path C:\dir and 2\\3", r"path C:\\dir and 2\\3"),
    ],
)
def test_markdown_escapes_become_plain_text(source: str, text: str) -> None:
    blocks, _ = convert(source, lambda _: None)
    assert blocks == [{"kind": "paragraph", "text": text}]


@pytest.mark.parametrize(
    ("source", "text"),
    [
        # A letter in italics or bold before the mark must not shift the pairing of the marks.
        ("*x*^2^ + 1", r"\(x^{2}\) + 1"),
        ("*x*^2^ – 2*x*^3^ = 0", r"\(x^{2}\) – 2\(x^{3}\) = 0"),  # noqa: RUF001
        ("charges *Q*~1~, *Q*~2~", r"charges \(Q_{1}\), \(Q_{2}\)"),
        ("**v**~0~ = 2 m/s", r"\(v_{0}\) = 2 m/s"),
        ("2*^x^* – 1", r"\(2^{x}\) – 1"),  # noqa: RUF001
        ("x^*n*^ terms", r"\(x^{n}\) terms"),
        # Greek letters, bars, whole numbers, escaped brackets, and a mark with nothing before it.
        ("θ^2^ and ρ~0~", r"\(θ^{2}\) and \(ρ_{0}\)"),  # noqa: RUF001
        ("|z|^2^", r"|z\(|^{2}\)"),
        ("10^3^ m", r"\(10^{3}\) m"),
        (r"\[XeF~3~\]^+^", r"[Xe\(F_{3}\)\(]^{+}\)"),
        ("^238^U decays", r"\({}^{238}\)U decays"),
        ("O~7~^2–^", r"\(O_{7}\)\({}^{2–}\)"),  # noqa: RUF001
        # One superscript written in two pieces is one superscript.
        ("a^n^^–1^", r"\(a^{n–1}\)"),  # noqa: RUF001
        ("*e^x^*^/*L*^", r"\(e^{x/L}\)"),
        ("*T~1~*~/2~", r"\(T_{1/2}\)"),
        ("5^#^ and 6^&^", r"\(5^{\#}\) and \(6^{\&}\)"),
        # Not powers or subscripts: spaces inside, a doubled mark, an escaped mark, math.
        ("about ~10 m and ~20 m", "about ~10 m and ~20 m"),
        ("~~(0)~~ kept", "~~(0)~~ kept"),
        (r"a\^b^ stays", "a^b^ stays"),
        (r"$a^*$ and $b^*$", r"\(a^*\) and \(b^*\)"),
    ],
)
def test_powers_and_subscripts(source: str, text: str) -> None:
    blocks, _ = convert(source, lambda _: None)
    assert blocks == [{"kind": "paragraph", "text": text}]


@pytest.mark.parametrize(
    ("source", "text"),
    [
        # Italics around math must not eat the asterisk inside the math.
        ("*Find $2*3$ now*", r"Find \(2*3\) now"),
        # Math is never rewritten.
        (r"$\text{A~1~~2~B}$", r"\(\text{A~1~~2~B}\)"),
        # Struck-through runs are not two halves of one subscript.
        ("~~1~~+~~2~~", "~~1~~+~~2~~"),
        # A doubled backslash must not close the math early.
        (r"x^a\\)b^", r"x^a\\)b^"),
        # An escaped space stays a space.
        (r"x^a\ b^", r"\(x^{a\ b}\)"),
        ("3.5^2^", r"\(3.5^{2}\)"),
    ],
)
def test_powers_leave_other_text_alone(source: str, text: str) -> None:
    blocks, _ = convert(source, lambda _: None)
    assert blocks == [{"kind": "paragraph", "text": text}]


def test_a_picture_name_with_marks_is_not_rewritten() -> None:
    blocks, _ = convert("![A](asset:x~a~~b~)", {"x~a~~b~": IMAGE_ID}.get)
    assert blocks == [{"kind": "image", "asset_id": IMAGE_ID, "alt_text": "A"}]


def test_a_very_long_number_is_read_quickly() -> None:
    # The match must not retry from every digit: this would take minutes if it did.
    start = time.perf_counter()
    blocks, _ = convert("1" * 100_000, lambda _: None)
    assert blocks == [{"kind": "paragraph", "text": "1" * 100_000}]
    assert time.perf_counter() - start < 5


def test_a_subscript_after_a_bracket_is_kept() -> None:
    blocks, notes = convert("Pb(NO~3~)~2~ forms", lambda _: None)
    assert "~" not in blocks[0]["text"]
    assert notes == []


@pytest.mark.parametrize(
    ("source", "text"),
    [
        ("5m in first\\\n2 seconds", "5m in first\n2 seconds"),
        ("so\\\n\nnow", "so"),  # before an empty line the backslash still goes
        ("the end\\", "the end"),
        ("a $x$\\\nb", "a \\(x\\)\nb"),
        ("a real one\\\\\nb", "a real one\\\\\nb"),  # two make one written backslash
        ("in text \\ and on", "in text \\\\ and on"),
    ],
)
def test_a_backslash_that_only_breaks_the_line_is_not_printed(source: str, text: str) -> None:
    blocks, _ = convert(source, lambda _: None)
    assert blocks[0] == {"kind": "paragraph", "text": text}


def test_line_ends_inside_an_equation_are_left_alone() -> None:
    blocks, _ = convert("$$a \\\\\n b\\\n c$$", lambda _: None)
    assert blocks == [{"kind": "equation", "format": "latex", "source": "a \\\\\nb\\\nc"}]
