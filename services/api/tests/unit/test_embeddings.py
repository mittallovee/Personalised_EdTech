"""M11 (F-04): the embedding interface, its checks, and embedding models in the catalogue (T97)."""

import math

import pytest

from qbank.modules.ai.names import ModelKind, Provider
from qbank.modules.ai.providers.base import (
    Embedder,
    ProviderError,
    ProviderErrorKind,
    checked_vectors,
)
from qbank.modules.ai.providers.demo import DemoProvider
from qbank.modules.ai.providers.fake import FakeProvider


def _cosine(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


@pytest.mark.parametrize(
    "answer",
    [
        None,
        [],  # fewer vectors than texts
        [[1.0, 0.0]],  # too short
        [[1.0, 0.0, 0.0, 0.0]],  # too long
        [[1.0, math.nan, 0.0]],
        [[1.0, math.inf, 0.0]],
        [[1.0, 10**400, 0.0]],
        [[1.0, True, 0.0]],
        [[1.0, "2", 0.0]],
        [[0.0, 0.0, 0.0]],  # no direction: closeness to it means nothing
    ],
)
def test_an_unusable_vector_is_bad_output(answer: object) -> None:
    with pytest.raises(ProviderError) as refused:
        checked_vectors(answer, count=1, dimensions=3)
    assert refused.value.kind is ProviderErrorKind.BAD_OUTPUT


def test_good_vectors_come_back_as_floats() -> None:
    assert checked_vectors([[1, 0.5, 0]], count=1, dimensions=3) == ((1.0, 0.5, 0.0),)


@pytest.mark.parametrize("adapter", [DemoProvider(Provider.GOOGLE), FakeProvider()])
def test_the_stand_in_providers_embed_the_size_asked_and_put_shared_words_close(
    adapter: Embedder,
) -> None:
    assert isinstance(adapter, Embedder)
    texts = [
        "a block slides down a smooth incline",
        "a block slides down a frictionless slope",
        "name the noble gases",
    ]
    result = adapter.embed("key", model_id="m", texts=texts, dimensions=768)
    first, second, other = checked_vectors(result.vectors, count=3, dimensions=768)
    assert _cosine(first, second) > _cosine(first, other)
    again = adapter.embed("key", model_id="m", texts=texts[:1], dimensions=768)
    assert again.vectors == (first,)


def test_only_openai_and_google_offer_an_embedding_model_in_the_demo() -> None:
    for provider in Provider:
        offers = [
            m for m in DemoProvider(provider).list_models("k") if m.kind is ModelKind.EMBEDDING
        ]
        assert bool(offers) == (provider in (Provider.OPENAI, Provider.GOOGLE))
    with pytest.raises(ProviderError):
        DemoProvider(Provider.ANTHROPIC).embed("k", model_id="m", texts=["x"], dimensions=8)
