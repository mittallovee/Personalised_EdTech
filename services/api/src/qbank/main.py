"""FastAPI application factory. Run with: ``uvicorn qbank.main:create_app --factory``."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from qbank.core.config import AppEnv, Settings, get_settings
from qbank.core.db import Database
from qbank.core.error_tracking import setup_error_tracking
from qbank.core.errors import install_error_handlers
from qbank.core.features_api import router as features_router
from qbank.core.logging import configure_logging, install_request_logging
from qbank.core.metrics import install_request_metrics, start_metrics_server, watch_pool
from qbank.core.migrations import migration_heads
from qbank.core.openapi import install_openapi
from qbank.core.origin import install_origin_check
from qbank.core.ratelimit import ConcurrencyGate, LoginRateLimiter, SlidingWindowLimiter
from qbank.core.telemetry import install_request_tracing, instrument_database, setup_tracing
from qbank.modules.ai.api import router as ai_router
from qbank.modules.ai.checks_api import router as ai_checks_router
from qbank.modules.ai.embedding_api import router as ai_embedding_router
from qbank.modules.ai.glossary_api import router as ai_glossary_router
from qbank.modules.ai.models_api import router as ai_models_router
from qbank.modules.ai.prompts_api import router as ai_prompts_router
from qbank.modules.ai.providers.registry import provider_for, use_demo_provider
from qbank.modules.ai.quality_api import router as ai_quality_router
from qbank.modules.ai.runs_api import router as ai_runs_router
from qbank.modules.ai.settings_api import router as ai_settings_router
from qbank.modules.ai.usage_api import router as ai_usage_router
from qbank.modules.ai.variants_api import router as ai_variants_router
from qbank.modules.assets.api import router as assets_router
from qbank.modules.audit.api import router as audit_router
from qbank.modules.datasetcopy.api import platform_router as copy_platform_router
from qbank.modules.datasetcopy.api import router as copy_router
from qbank.modules.health.api import router as health_router
from qbank.modules.identity.api import router as identity_router
from qbank.modules.identity.authenticator import SessionCookieAuthenticator
from qbank.modules.identity.google import GoogleOidc
from qbank.modules.identity.google_api import router as google_router
from qbank.modules.identity.second_factor_api import router as second_factor_router
from qbank.modules.ingestion.api import router as ingestion_router
from qbank.modules.ingestion.extract_api import router as ingestion_extract_router
from qbank.modules.ingestion.golden_api import router as ingestion_golden_router
from qbank.modules.ingestion.groups_api import router as ingestion_groups_router
from qbank.modules.ingestion.storage_api import router as storage_router
from qbank.modules.notifications.api import router as notifications_router
from qbank.modules.organizations.api import router as organizations_router
from qbank.modules.organizations.members_api import router as members_router
from qbank.modules.organizations.ownership_api import router as ownership_router
from qbank.modules.questions.api import router as questions_router
from qbank.modules.questions.bulk_api import router as bulk_router
from qbank.modules.questions.duplicates_api import router as duplicates_router
from qbank.modules.questions.equation_api import router as equations_router
from qbank.modules.questions.export_api import router as export_router
from qbank.modules.questions.extras_api import bulk_router as extras_bulk_router
from qbank.modules.questions.extras_api import router as extras_router
from qbank.modules.questions.history_api import router as history_router
from qbank.modules.questions.passage_api import checkpoints_router as passage_revisions_router
from qbank.modules.questions.passage_api import router as passages_router
from qbank.modules.questions.settings_api import router as settings_router
from qbank.modules.questions.templates_api import router as templates_router
from qbank.modules.quicktests.api import router as quicktests_router
from qbank.modules.review.api import router as review_router
from qbank.modules.search.api import router as bank_router
from qbank.modules.taxonomy.api import catalogues as catalogues_router
from qbank.modules.taxonomy.api import router as taxonomy_router
from qbank.modules.taxonomy.catalogue_api import exams_router, sources_router
from qbank.modules.taxonomy.concepts_api import router as concepts_router
from qbank.modules.taxonomy.import_api import router as import_router
from qbank.modules.taxonomy.links_api import router as links_router
from qbank.modules.taxonomy.suggest_api import router as suggest_router


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level, service="api", environment=settings.app_env.value)
    setup_tracing(settings, "api")
    setup_error_tracking(settings, "api")
    database = Database(settings.database_url)
    watch_pool(database)
    if settings.metrics_port:
        start_metrics_server(settings.metrics_port)
    instrument_database(database.engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        yield
        database.dispose()

    is_production = settings.app_env == AppEnv.PRODUCTION
    app = FastAPI(
        title="Question Bank API",
        version="0.1.0",
        docs_url=None if is_production else "/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.db = database
    app.state.ai_keyring = settings.ai_keyring()
    if settings.ai_demo_provider:
        structlog.get_logger("qbank.ai").warning("ai_demo_provider_on")  # answers are made up
        use_demo_provider()  # also covers the model refresh job, which asks the registry itself
    app.state.ai_providers = provider_for  # tests swap in a fake provider here
    app.state.migration_heads = migration_heads(settings.migrations_dir)
    # Ways a caller can sign in, tried in order (ADR-0006). Bearer tokens join this list in P4.
    app.state.authenticators = [SessionCookieAuthenticator(database, settings)]
    app.state.login_limiter = LoginRateLimiter(
        per_ip=settings.login_attempts_per_ip,
        per_email=settings.login_attempts_per_email,
        window_seconds=settings.login_rate_window_seconds,
    )
    app.state.import_upload_limiter = SlidingWindowLimiter(
        settings.import_uploads_per_user, settings.import_upload_window_seconds
    )
    app.state.import_parse_gate = ConcurrencyGate(settings.import_parses_at_once)
    app.state.storage = settings.storage()
    app.state.asset_upload_limiter = SlidingWindowLimiter(
        settings.asset_uploads_per_user, settings.asset_upload_window_seconds
    )
    app.state.ingest_upload_limiter = SlidingWindowLimiter(
        settings.ingest_uploads_per_user, settings.ingest_upload_window_seconds
    )
    app.state.image_decode_gate = ConcurrencyGate(settings.image_decodes_at_once)
    app.state.search_limiter = SlidingWindowLimiter(
        settings.searches_per_user, settings.search_window_seconds
    )

    # Google sign-in is available only when its client ID and secret are configured (B-02).
    app.state.google = (
        GoogleOidc(settings.google_client_id, settings.google_client_secret.get_secret_value())
        if settings.google_client_id and settings.google_client_secret
        else None
    )

    install_origin_check(app, settings.allowed_origins)  # added first, so it runs inside logging
    install_request_logging(app)
    install_request_tracing(app)  # after logging, so log lines carry the trace ID
    install_request_metrics(app)  # last added = outermost: it also counts the logged 500s
    install_error_handlers(app)
    app.include_router(health_router)
    app.include_router(identity_router)
    app.include_router(google_router)
    app.include_router(second_factor_router)
    app.include_router(audit_router)
    app.include_router(organizations_router)
    app.include_router(members_router)
    app.include_router(ownership_router)
    app.include_router(catalogues_router)
    app.include_router(taxonomy_router)
    app.include_router(assets_router)
    app.include_router(concepts_router)
    app.include_router(links_router)
    app.include_router(suggest_router)
    app.include_router(import_router)
    app.include_router(exams_router)
    app.include_router(sources_router)
    app.include_router(bulk_router)  # before the {question_id} routes
    app.include_router(export_router)  # before the {question_id} routes
    app.include_router(questions_router)
    app.include_router(history_router)
    app.include_router(extras_router)
    app.include_router(extras_bulk_router)
    app.include_router(duplicates_router)
    app.include_router(passages_router)
    app.include_router(passage_revisions_router)
    app.include_router(settings_router)
    app.include_router(templates_router)
    app.include_router(equations_router)
    app.include_router(notifications_router)
    app.include_router(bank_router)
    app.include_router(review_router)
    app.include_router(ai_router)
    app.include_router(ai_models_router)
    app.include_router(ai_settings_router)
    app.include_router(ai_embedding_router)
    app.include_router(ai_variants_router)
    app.include_router(ai_usage_router)
    app.include_router(ai_quality_router)
    app.include_router(ai_prompts_router)
    app.include_router(ai_glossary_router)
    app.include_router(ai_runs_router)
    app.include_router(ai_checks_router)
    app.include_router(features_router)
    app.include_router(ingestion_router)
    app.include_router(quicktests_router)
    app.include_router(ingestion_extract_router)
    app.include_router(ingestion_golden_router)
    app.include_router(ingestion_groups_router)
    app.include_router(storage_router)
    app.include_router(copy_platform_router)
    app.include_router(copy_router)
    install_openapi(app)
    return app
