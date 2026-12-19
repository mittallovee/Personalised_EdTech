"""Public interface of the ingestion module: what other modules, the workers and the API use.

Only names here may be imported from outside the module. Nothing here opens an untrusted document:
parsing lives in ``qbank.modules.ingestion.render``, which only the sandboxed worker imports.
"""

from qbank.modules.ingestion.storage_usage import measure_pages

# Jobs only the sandboxed worker may take (it opens untrusted files); the normal worker skips them.
RENDER_JOB = "ingest.render"
SANDBOX_JOB_TYPES = frozenset({RENDER_JOB})
# Reading pages with AI: the normal worker, which holds the AI keys (the sandbox holds none).
EXTRACT_JOB = "ingest.extract"
# Deleting an original for good (M13 13c): the normal worker, which holds the storage rights.
PURGE_JOB = "ingest.purge"

__all__ = ["EXTRACT_JOB", "PURGE_JOB", "RENDER_JOB", "SANDBOX_JOB_TYPES", "measure_pages"]
