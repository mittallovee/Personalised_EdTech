from uuid import UUID

from qbank.modules.papers.autofill import components, match


def test_quota_matching_reassigns_first_family_instead_of_reporting_false_shortage() -> None:
    family_a, family_b, hard_a, hard_b, moderate_a = (UUID(int=i) for i in range(1, 6))
    slots = [8, 4]
    choices = {8: {family_a: hard_a, family_b: hard_b}, 4: {family_a: moderate_a}}
    assert match(slots, choices) == [hard_b, moderate_a]
    assert match(slots, {8: {family_a: hard_a}, 4: {family_a: moderate_a}}).count(None) == 1
    assert match(slots, {8: {family_b: hard_b}, 4: {}}) == [hard_b, None]


def test_components_keep_shared_ancestors_and_chains_in_one_family() -> None:
    a, b, c, d = (UUID(int=i) for i in range(1, 5))
    assert components({b: {a}, c: {a, b}}, [b, c, d]) == {b: a, c: a, d: d}
