"""Changing only some labels of a content (D-17)."""

from qbank.modules.questions.label_patch import patched_content


def test_only_the_given_labels_change_and_the_original_is_kept() -> None:
    content = {"language": "en", "metadata": {"difficulty": 3, "bloom_level": "APPLY"}}

    patched = patched_content(content, {"difficulty": 7, "bloom_level": None})

    assert patched == {"language": "en", "metadata": {"difficulty": 7}}
    assert content["metadata"] == {"difficulty": 3, "bloom_level": "APPLY"}


def test_added_concepts_are_appended_once() -> None:
    content = {"metadata": {"primary_concept_id": "p", "secondary_concept_ids": ["a"]}}

    patched = patched_content(content, {}, add_concepts=["a", "b", "p"])

    assert patched["metadata"]["secondary_concept_ids"] == ["a", "b"]


def test_the_new_main_concept_leaves_the_others() -> None:
    content = {"metadata": {"primary_concept_id": "p", "secondary_concept_ids": ["a", "b"]}}

    patched = patched_content(content, {"primary_concept_id": "a"})

    assert patched["metadata"] == {"primary_concept_id": "a", "secondary_concept_ids": ["b"]}


def test_content_without_labels_gets_only_the_new_ones() -> None:
    assert patched_content({}, {"difficulty": 1}) == {"metadata": {"difficulty": 1}}
