"""
Observability setup for the Edumin backend.

Provides:
- OpenTelemetry tracing with OTLP gRPC exporter (falls back to console if unavailable)
- FastAPI auto-instrumentation via FastAPIInstrumentor
- Sentry SDK integration (only when SENTRY_DSN is configured)

Usage::

    from fastapi import FastAPI
    from app.core.observability import setup_observability, get_tracer

    app = FastAPI()
    setup_observability(app)

    tracer = get_tracer(__name__)
    with tracer.start_as_current_span("my-operation"):
        ...
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

if TYPE_CHECKING:
    from fastapi import FastAPI

logger = logging.getLogger(__name__)


def _build_resource(app_name: str, app_version: str, environment: str) -> Resource:
    """Build an OTel Resource with standard service attributes."""
    return Resource.create(
        {
            "service.name": app_name,
            "service.version": app_version,
            "deployment.environment": environment,
        }
    )


def _create_otlp_exporter(endpoint: str) -> object | None:
    """
    Attempt to create an OTLP gRPC span exporter.

    Returns the exporter on success, or ``None`` if the package is not
    installed or the endpoint cannot be reached.  The caller is responsible
    for logging a warning when ``None`` is returned.
    """
    try:
        # opentelemetry-exporter-otlp-proto-grpc is an optional dependency;
        # import lazily so the rest of the module works without it.
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (  # type: ignore[import]
            OTLPSpanExporter,
        )

        return OTLPSpanExporter(endpoint=endpoint, insecure=True)
    except ImportError:
        logger.warning(
            "opentelemetry-exporter-otlp-proto-grpc is not installed. "
            "Falling back to ConsoleSpanExporter. "
            "Install it with: pip install opentelemetry-exporter-otlp-proto-grpc"
        )
        return None
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "Failed to initialise OTLP exporter at %s: %s. "
            "Falling back to ConsoleSpanExporter.",
            endpoint,
            exc,
        )
        return None


def setup_observability(app: "FastAPI") -> None:
    """
    Initialise OpenTelemetry tracing and Sentry for the given FastAPI application.

    Steps performed:
    1. Build a ``TracerProvider`` backed by the OTLP gRPC exporter (or a
       ``ConsoleSpanExporter`` if the OTLP package is missing / endpoint
       unreachable).
    2. Register the provider as the global OTel tracer provider.
    3. Instrument the FastAPI ``app`` with ``FastAPIInstrumentor``.
    4. Initialise the Sentry SDK when ``settings.SENTRY_DSN`` is non-empty.

    Parameters
    ----------
    app:
        The FastAPI application instance to instrument.
    """
    # Import here to avoid a circular import at module level.
    from app.core.config import settings

    # ------------------------------------------------------------------
    # 1. Build TracerProvider
    # ------------------------------------------------------------------
    resource = _build_resource(
        app_name=settings.APP_NAME,
        app_version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
    )
    provider = TracerProvider(resource=resource)

    # ------------------------------------------------------------------
    # 2. Attach span exporter
    # ------------------------------------------------------------------
    otlp_exporter = _create_otlp_exporter(settings.OTEL_EXPORTER_OTLP_ENDPOINT)
    if otlp_exporter is not None:
        provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
        logger.info(
            "OpenTelemetry OTLP exporter configured at %s",
            settings.OTEL_EXPORTER_OTLP_ENDPOINT,
        )
    else:
        # Graceful fallback — emit spans to stdout so traces are never silently lost.
        provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
        logger.warning(
            "OpenTelemetry is using ConsoleSpanExporter. "
            "Set OTEL_EXPORTER_OTLP_ENDPOINT and install "
            "opentelemetry-exporter-otlp-proto-grpc for production tracing."
        )

    # ------------------------------------------------------------------
    # 3. Register as global provider
    # ------------------------------------------------------------------
    trace.set_tracer_provider(provider)
    logger.info("OpenTelemetry TracerProvider registered.")

    # ------------------------------------------------------------------
    # 4. Instrument FastAPI
    # ------------------------------------------------------------------
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor  # type: ignore[import]

        FastAPIInstrumentor.instrument_app(app)
        logger.info("FastAPIInstrumentor applied to application.")
    except ImportError:
        logger.warning(
            "opentelemetry-instrumentation-fastapi is not installed; "
            "FastAPI auto-instrumentation skipped."
        )

    # ------------------------------------------------------------------
    # 5. Sentry SDK (optional)
    # ------------------------------------------------------------------
    if settings.SENTRY_DSN:
        try:
            import sentry_sdk  # type: ignore[import]
            from sentry_sdk.integrations.fastapi import FastApiIntegration  # type: ignore[import]
            from sentry_sdk.integrations.starlette import StarletteIntegration  # type: ignore[import]

            sentry_sdk.init(
                dsn=settings.SENTRY_DSN,
                environment=settings.ENVIRONMENT,
                release=f"{settings.APP_NAME}@{settings.APP_VERSION}",
                # Capture 100 % of transactions in non-production; tune per env.
                traces_sample_rate=1.0 if settings.ENVIRONMENT != "production" else 0.1,
                integrations=[
                    StarletteIntegration(transaction_style="endpoint"),
                    FastApiIntegration(transaction_style="endpoint"),
                ],
                # Do not send PII (emails, student answers) to Sentry.
                send_default_pii=False,
            )
            logger.info("Sentry SDK initialised (environment=%s).", settings.ENVIRONMENT)
        except ImportError:
            logger.warning(
                "sentry-sdk is not installed; Sentry integration skipped. "
                "Install it with: pip install sentry-sdk[fastapi]"
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to initialise Sentry SDK: %s", exc)
    else:
        logger.info("SENTRY_DSN not set; Sentry integration disabled.")


def get_tracer(name: str) -> trace.Tracer:
    """
    Return a named OpenTelemetry ``Tracer``.

    Convenience wrapper around ``opentelemetry.trace.get_tracer`` so callers
    do not need to import from ``opentelemetry`` directly.

    Parameters
    ----------
    name:
        Instrumentation scope name — typically ``__name__`` of the calling
        module (e.g. ``"app.services.evaluation_service"``).

    Returns
    -------
    trace.Tracer
        A tracer bound to the currently registered global ``TracerProvider``.

    Example
    -------
    ::

        tracer = get_tracer(__name__)

        async def evaluate(session_id: str) -> dict:
            with tracer.start_as_current_span("evaluate-session") as span:
                span.set_attribute("session.id", session_id)
                ...
    """
    return trace.get_tracer(name)
