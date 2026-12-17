"""Public interface of the AI module: what other modules and the command line use."""

from qbank.core.secretbox import Keyring, KeyUnreadable
from qbank.modules.ai.diagrams.spike import SpikeError, scan_from
from qbank.modules.ai.diagrams.spike import estimate as spike_estimate
from qbank.modules.ai.diagrams.spike import run as run_spike
from qbank.modules.ai.diagrams.spike import score as score_spike
from qbank.modules.ai.embedding_backfill import backfill_current, end_backfill
from qbank.modules.ai.embedding_calls import (
    DIMENSIONS as EMBEDDING_DIMENSIONS,
)
from qbank.modules.ai.embedding_calls import (
    EmbeddingCall,
    EmbeddingOutcome,
    EmbeddingTarget,
    embedding_target,
    make_embedding,
    reserve_embedding,
    settle_embedding,
)
from qbank.modules.ai.keys import open_key, reseal_all
from qbank.modules.ai.metered import (
    CallOutcome,
    MeteredCall,
    check_model,
    estimate_cost,
    make_call,
    release_reservation,
    reserve_call,
    settle_call,
)
from qbank.modules.ai.names import Provider
from qbank.modules.ai.orchestrator import ProviderFactory
from qbank.modules.ai.providers.base import (
    AIProvider,
    BatchProvider,
    ModelInfo,
    ProviderError,
    ProviderErrorKind,
    StructuredRequest,
    StructuredResult,
)
from qbank.modules.ai.providers.registry import provider_for
from qbank.modules.ai.providers.smoke import smoke, smoke_batch

__all__ = [
    "EMBEDDING_DIMENSIONS",
    "AIProvider",
    "BatchProvider",
    "CallOutcome",
    "EmbeddingCall",
    "EmbeddingOutcome",
    "EmbeddingTarget",
    "KeyUnreadable",
    "Keyring",
    "MeteredCall",
    "ModelInfo",
    "Provider",
    "ProviderError",
    "ProviderErrorKind",
    "ProviderFactory",
    "SpikeError",
    "StructuredRequest",
    "StructuredResult",
    "backfill_current",
    "check_model",
    "embedding_target",
    "end_backfill",
    "estimate_cost",
    "make_call",
    "make_embedding",
    "open_key",
    "provider_for",
    "release_reservation",
    "reseal_all",
    "reserve_call",
    "reserve_embedding",
    "run_spike",
    "scan_from",
    "score_spike",
    "settle_call",
    "settle_embedding",
    "smoke",
    "smoke_batch",
    "spike_estimate",
]
