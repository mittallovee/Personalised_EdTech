"""M14 L-07. Synthetic examples only."""

from collections import Counter

from qbank.modules.master_dataset.structure import chapter_class, concept_usage, concepts


def test_chapter_class_matches_starter() -> None:
    assert chapter_class(11) == "Class 11"
    assert chapter_class(" 12 ") == "Class 12"
    assert chapter_class(None) is None
    assert chapter_class("unknown") is None


def test_one_vote_per_question_and_discipline_before_class() -> None:
    usage = concept_usage(
        [
            ("CHE", "c", '["  Tiny   wheel ", "tiny wheel"]'),
            ("PHY", "p", '["TINY WHEEL"]'),
            ("PHY", "q", '["tiny wheel"]'),
            ("PHY", "q", '["tiny wheel", "", 3]'),
            ("CHE", "c", "broken"),
        ]
    )
    assert usage.invalid == 3
    assert usage.chapters == {
        ("c", "tiny wheel"): 1,
        ("p", "tiny wheel"): 1,
        ("q", "tiny wheel"): 2,
    }
    parents = {
        "c": "subject:CHE:Class 11",
        "p": "subject:PHY:Class 11",
        "q": "subject:PHY:Class 12",
    }
    notes: Counter[str] = Counter()
    (item,) = concepts(usage, parents, notes)
    assert item.name == "Tiny wheel"
    assert item.parent == parents["q"]
    assert notes == {"other_subjects": 1}


def test_ambiguous_concepts_are_reported() -> None:
    usage = concept_usage([("CHE", "c", '["X"]'), ("MAT", "m", '["x"]'), (None, None, '["Y"]')])
    items = concepts(usage, {}, Counter())
    assert [item.problem for item in items] == ["subject_tie", "missing_subject"]
