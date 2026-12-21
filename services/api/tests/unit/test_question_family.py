from uuid import UUID, uuid4

from qbank.modules.questions.domain.family import MAX_LINKS, family_facts


def test_mixed_family_keeps_the_first_edge_and_last_question() -> None:
    root, variant, translation, last = (uuid4() for _ in range(4))
    links: dict[UUID, tuple[UUID | None, str | None]] = {
        root: (None, None),
        variant: (root, "VARIANT"),
        translation: (variant, "TRANSLATION"),
        last: (translation, "VARIANT"),
    }
    assert family_facts(root, links.get) == (root, "ORIGINAL")
    assert family_facts(translation, links.get) == (root, "TRANSLATION")
    assert family_facts(last, links.get) == (root, "VARIANT")


def test_cycle_and_missing_source_leave_the_root_unknown() -> None:
    a, b = uuid4(), uuid4()
    links = {a: (b, "TRANSLATION"), b: (a, "VARIANT")}
    assert family_facts(a, links.get) == (None, "TRANSLATION")
    del links[b]
    assert family_facts(a, links.get) == (None, "TRANSLATION")


def test_the_walk_stops_after_fifty_links() -> None:
    ids = [uuid4() for _ in range(MAX_LINKS + 2)]
    links: dict[UUID, tuple[UUID | None, str | None]] = {
        ids[i]: (ids[i + 1], "VARIANT") for i in range(MAX_LINKS + 1)
    }
    links[ids[-1]] = (None, None)
    assert family_facts(ids[1], links.get) == (ids[-1], "VARIANT")
    assert family_facts(ids[0], links.get) == (None, "VARIANT")
