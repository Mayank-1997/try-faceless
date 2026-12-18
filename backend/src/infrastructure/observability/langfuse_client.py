"""Langfuse client wrapper for LLM tracing and observability.

Provides a thin, conditional wrapper around the official ``langfuse``
Python SDK (v3+/OTel-based).  If credentials are not configured or the
feature is disabled, all calls are no-ops so the application runs
unchanged.

The public API of this wrapper is unchanged from the v2 era
(``start_trace``, ``generation``, ``span``, ``update_trace``,
``shutdown``) so callers do not need to know which SDK major version is
installed underneath.
"""

from __future__ import annotations

import contextlib
import re
from datetime import datetime
from typing import Any

from src.core.config_service import ConfigService
from src.core.logging import get_logger

_TRACE_ID_RE = re.compile(r"^[0-9a-f]{32}$")


class LangfuseClient:
    """Conditional Langfuse client for tracing LLM calls and agent runs."""

    def __init__(self, config: ConfigService) -> None:
        """Create the Langfuse client.

        Args:
            config: The central configuration service.
        """
        self._config = config
        self._logger = get_logger(__name__)
        self._client: Any = None
        self._open_traces: dict[str, Any] = {}
        self.enabled = self._should_enable()

        if self.enabled:
            try:
                from langfuse import Langfuse  # type: ignore[import-untyped]

                self._client = Langfuse(
                    public_key=config.langfuse.public_key,
                    secret_key=config.langfuse.secret_key,
                    host=config.langfuse.host,
                    release=config.langfuse.release or None,
                )
                self._logger.info(
                    "langfuse_client_initialized",
                    host=config.langfuse.host,
                    release=config.langfuse.release,
                )
            except Exception as exc:
                self._logger.error("langfuse_init_failed", error=str(exc))
                self.enabled = False

    def _should_enable(self) -> bool:
        """Check whether Langfuse is enabled and properly configured."""
        return bool(
            self._config.langfuse.enabled
            and self._config.langfuse.public_key
            and self._config.langfuse.secret_key
            and self._config.langfuse.host
        )

    @staticmethod
    def _normalize_trace_id(trace_id: str) -> str | None:
        """Return a valid Langfuse trace ID, or ``None`` if unusable.

        The OTel-based SDK requires 32-char lowercase hex trace IDs.
        Callers sometimes pass correlation IDs or empty strings; those
        are mapped to a deterministic valid ID via ``create_trace_id``
        so repeated calls with the same value share one trace.
        """
        if not trace_id:
            return None
        if _TRACE_ID_RE.match(trace_id):
            return trace_id
        try:
            from langfuse import Langfuse  # type: ignore[import-untyped]

            return Langfuse.create_trace_id(seed=trace_id)
        except Exception:
            return None

    def _trace_context(self, trace_id: str) -> dict[str, str] | None:
        """Build the ``trace_context`` payload for ``start_observation``."""
        normalized = self._normalize_trace_id(trace_id)
        if normalized is None:
            return None
        return {"trace_id": normalized}

    def start_trace(
        self,
        *,
        name: str,
        user_id: str | None = None,
        session_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str | None:
        """Start a new top-level trace and return its ID."""
        if not self.enabled or self._client is None:
            return None

        try:
            from langfuse import propagate_attributes  # type: ignore[import-untyped]

            trace_id = self._client.create_trace_id()
            trace_meta = dict(metadata or {})
            with propagate_attributes(
                user_id=user_id,
                session_id=session_id,
                trace_name=name,
                metadata=trace_meta or None,
            ):
                observation = self._client.start_observation(
                    trace_context={"trace_id": trace_id},
                    name=name,
                    as_type="span",
                    metadata=trace_meta or None,
                )
            self._open_traces[trace_id] = observation
            return trace_id
        except Exception as exc:
            self._logger.error("langfuse_trace_failed", error=str(exc))
            return None

    def generation(
        self,
        *,
        trace_id: str,
        name: str,
        provider: str = "",
        model: str = "",
        input_content: Any = None,
        output_content: Any = None,
        input_tokens: int = 0,
        output_tokens: int = 0,
        total_tokens: int = 0,
        input_cost: float = 0.0,
        output_cost: float = 0.0,
        cost_usd: float = 0.0,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Record an LLM generation observation inside a trace.

        Note: the OTel-based SDK does not accept explicit start/end
        timestamps for observations; ``start_time``/``end_time`` are
        accepted for backwards compatibility but currently unused.
        """
        if not self.enabled or self._client is None:
            return

        trace_context = self._trace_context(trace_id)
        if trace_context is None:
            return

        meta: dict[str, Any] = {"cost_usd": cost_usd}
        if provider:
            meta["provider"] = provider
        if metadata:
            meta.update(metadata)

        total_cost = round(input_cost + output_cost, 6) or cost_usd
        try:
            observation = self._client.start_observation(
                trace_context=trace_context,
                name=name,
                as_type="generation",
                model=model or None,
                input=input_content,
                metadata=meta,
                usage_details={
                    "input": input_tokens,
                    "output": output_tokens,
                    "total": total_tokens,
                },
                cost_details={
                    "input": input_cost,
                    "output": output_cost,
                    "total": total_cost,
                },
            )
            if output_content is not None:
                observation.update(output=output_content)
            observation.end()
        except Exception as exc:
            self._logger.error("langfuse_generation_failed", error=str(exc))

    def span(
        self,
        *,
        trace_id: str,
        name: str,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        input_content: Any = None,
        output_content: Any = None,
        metadata: dict[str, Any] | None = None,
    ) -> str | None:
        """Record a span (e.g. a workflow step) inside an existing trace.

        Note: the OTel-based SDK does not accept explicit start/end
        timestamps; ``start_time``/``end_time`` are accepted for
        backwards compatibility but currently unused.
        """
        if not self.enabled or self._client is None:
            return None

        trace_context = self._trace_context(trace_id)
        if trace_context is None:
            return None

        span_id = ""
        try:
            observation = self._client.start_observation(
                trace_context=trace_context,
                name=name,
                as_type="span",
                input=input_content,
                metadata=metadata or None,
            )
            span_id = getattr(observation, "id", "") or ""
            if output_content is not None:
                observation.update(output=output_content)
            observation.end()
        except Exception as exc:
            self._logger.error("langfuse_span_failed", error=str(exc))
            return None
        return span_id or None

    def update_trace(
        self,
        *,
        trace_id: str,
        output: Any = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Update an existing trace with output and metadata."""
        if not self.enabled or self._client is None:
            return

        normalized = self._normalize_trace_id(trace_id)
        if normalized is None:
            return

        try:
            observation = self._open_traces.pop(normalized, None)
            if observation is not None:
                observation.update(output=output, metadata=metadata or None)
                observation.end()
            else:
                # Trace was not opened via start_trace (or was already
                # closed). Attach a terminal span so the output still
                # lands on the trace.
                fallback = self._client.start_observation(
                    trace_context={"trace_id": normalized},
                    name="trace",
                    as_type="span",
                    output=output,
                    metadata=metadata or None,
                )
                fallback.end()
        except Exception as exc:
            self._logger.error("langfuse_update_trace_failed", error=str(exc))

    async def shutdown(self) -> None:
        """Flush pending Langfuse events on shutdown."""
        if not self.enabled or self._client is None:
            return

        try:
            # End any still-open trace roots so they are exported.
            for observation in self._open_traces.values():
                with contextlib.suppress(Exception):
                    observation.end()
            self._open_traces.clear()
            self._client.flush()
            self._client.shutdown()
        except Exception as exc:
            self._logger.error("langfuse_flush_failed", error=str(exc))
