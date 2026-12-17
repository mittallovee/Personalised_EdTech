"""M11 11c (F-04, test T97 in part): the text sent for a question, its hash and the cost estimate.

All pure: no database and no provider."""

from decimal import Decimal
from uuid import UUID

from qbank.modules.ai.embedding_calls import embedding_cost, estimate_tokens
from qbank.modules.ai.models import AiModel
from qbank.modules.search.embeddings import MAX_CHARS, embedding_text, text_hash

MODEL_A = UUID(int=1)
MODEL_B = UUID(int=2)


def test_a_short_text_is_sent_whole_and_trimmed() -> None:
    assert embedding_text("  What is 2 + 3? 4 5 6 7  ") == ("What is 2 + 3? 4 5 6 7", False)
    assert embedding_text("   ") == ("", False)


def test_a_long_text_is_cut_at_a_word_below_the_limit() -> None:
    words = " ".join(["velocity"] * 400)  # 3,599 characters
    sent, cut = embedding_text(words)
    assert cut is True
    assert len(sent) <= MAX_CHARS
    assert sent.endswith("velocity")  # never half a word
    assert words.startswith(sent)


def test_a_long_text_without_spaces_is_cut_at_the_limit() -> None:
    sent, cut = embedding_text("x" * (MAX_CHARS + 50))
    assert (len(sent), cut) == (MAX_CHARS, True)


def test_the_hash_names_both_the_text_and_the_model() -> None:
    same = text_hash(MODEL_A, "a text")
    assert same == text_hash(MODEL_A, "a text")
    assert len(same) == 64 and int(same, 16) >= 0
    assert text_hash(MODEL_A, "a text.") != same
    assert text_hash(MODEL_B, "a text") != same


def test_the_estimate_is_exact_decimals_rounded_up() -> None:
    model = AiModel(provider="OPENAI", model_id="m", display_name="m", price_in=Decimal("0.02"))
    assert estimate_tokens(["abc", "abcd"]) == 3  # 7 characters at 3 a token, rounded up
    assert embedding_cost(model, 1_000_000) == Decimal("0.020000")
    assert embedding_cost(model, 1) == Decimal("0.000001")  # 0.00000002 rounds up, never to 0
    assert embedding_cost(AiModel(provider="OPENAI", model_id="n", display_name="n"), 10) is None
