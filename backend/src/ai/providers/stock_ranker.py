"""Stock video candidate ranking via a cheap vision LLM.

Instead of downloading the first stock-video search hit, the stock
provider collects a pool of candidates, prefilters them with a cheap
metadata heuristic, then asks a small vision model (Gemini Flash) to
score the finalists 0-100 against the scene description.  The highest
scoring candidate is downloaded.

Cost is a single batched LLM call per scene (~2k input tokens + a few
small preview images) — fractions of a cent on the Flash model.
"""

from __future__ import annotations

import asyncio
import io
from dataclasses import dataclass, field
from typing import Any

import httpx

from src.core.logging import get_logger

_THUMBNAIL_MAX_PX = 512
_THUMBNAIL_TIMEOUT = 10


@dataclass
class StockVideoCandidate:
    """A single stock-video search result with download + preview info."""

    provider: str  # "pexels" | "pixabay"
    media_id: str
    page_url: str
    title: str  # human-readable text used for metadata matching
    duration: float | None
    width: int
    height: int
    download_url: str
    thumbnail_url: str | None = None
    relevance: float = 0.0  # heuristic prefilter score
    llm_score: float | None = None  # vision-model confidence 0-100
    llm_reason: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


class StockMediaRanker:
    """Ranks stock video candidates with a vision-capable LLM.

    Uses ``google.generativeai`` directly (same pattern as the other
    providers) so it stays decoupled from the LLM gateway/registry.
    Any failure degrades gracefully to the heuristic ordering.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.5-flash",
        *,
        timeout: int = 60,
        max_candidates: int = 5,
        langfuse_client: Any = None,
        cost_input_per_1k: float = 0.0003,
        cost_output_per_1k: float = 0.0015,
    ) -> None:
        self._api_key = api_key
        self._model_name = model
        self._timeout = timeout
        self._max_candidates = max(1, max_candidates)
        self._langfuse = langfuse_client
        self._cost_input_per_1k = cost_input_per_1k
        self._cost_output_per_1k = cost_output_per_1k
        self._logger = get_logger(__name__)
        self._model: Any = None

    def _ensure_model(self) -> Any:
        if self._model is None:
            import google.generativeai as genai

            genai.configure(api_key=self._api_key)
            self._model = genai.GenerativeModel(self._model_name)
        return self._model

    async def rank(
        self,
        scene_prompt: str,
        duration_seconds: float,
        candidates: list[StockVideoCandidate],
        *,
        trace_id: str | None = None,
    ) -> list[StockVideoCandidate]:
        """Score candidates against the scene prompt; return best-first.

        Candidates are expected to be prefiltered to ``max_candidates``.
        On any failure the input order (heuristic ranking) is returned.
        """
        if not candidates:
            return candidates
        if len(candidates) == 1:
            candidates[0].llm_score = 100.0
            return candidates

        try:
            thumbnails = await self._fetch_thumbnails(candidates)
            scored = await self._score_with_vision(
                scene_prompt, duration_seconds, candidates, thumbnails,
                trace_id=trace_id,
            )
        except Exception as exc:
            self._logger.warning(
                "stock_ranker_failed_fallback_to_heuristic",
                error=str(exc),
            )
            return candidates

        if scored is None:
            return candidates

        for candidate, score, reason in scored:
            candidate.llm_score = score
            candidate.llm_reason = reason

        ordered = sorted(
            candidates,
            key=lambda c: (
                c.llm_score if c.llm_score is not None else -1.0,
                c.relevance,
            ),
            reverse=True,
        )
        self._logger.info(
            "stock_video_ranked",
            prompt=scene_prompt[:200],
            scores=[
                {
                    "provider": c.provider,
                    "id": c.media_id,
                    "score": c.llm_score,
                    "reason": c.llm_reason[:120],
                }
                for c in ordered
            ],
        )
        return ordered

    # -------------------------------------------------------------------
    # Thumbnail fetching
    # -------------------------------------------------------------------
    async def _fetch_thumbnails(
        self, candidates: list[StockVideoCandidate]
    ) -> dict[int, Any]:
        """Download preview images; returns {candidate_index: PIL.Image}."""
        from PIL import Image

        async def _one(index: int, url: str) -> tuple[int, Any]:
            try:
                async with httpx.AsyncClient(
                    timeout=_THUMBNAIL_TIMEOUT, follow_redirects=True
                ) as client:
                    resp = await client.get(url)
                    resp.raise_for_status()
                img = Image.open(io.BytesIO(resp.content)).convert("RGB")
                img.thumbnail((_THUMBNAIL_MAX_PX, _THUMBNAIL_MAX_PX))
                return index, img
            except Exception as exc:
                self._logger.debug(
                    "stock_thumbnail_fetch_failed",
                    url=url[:120],
                    error=str(exc),
                )
                return index, None

        tasks = [
            _one(i, c.thumbnail_url)
            for i, c in enumerate(candidates)
            if c.thumbnail_url
        ]
        results = await asyncio.gather(*tasks)
        return {i: img for i, img in results if img is not None}

    # -------------------------------------------------------------------
    # Vision scoring
    # -------------------------------------------------------------------
    async def _score_with_vision(
        self,
        scene_prompt: str,
        duration_seconds: float,
        candidates: list[StockVideoCandidate],
        thumbnails: dict[int, Any],
        *,
        trace_id: str | None = None,
    ) -> list[tuple[StockVideoCandidate, float, str]] | None:
        """One batched Gemini call returning per-candidate scores."""
        if not thumbnails:
            # No previews at all — metadata-only scoring isn't worth an
            # LLM call; keep the heuristic order.
            return None

        lines = []
        for i, c in enumerate(candidates, start=1):
            dur = f"{c.duration:.1f}s" if c.duration else "unknown"
            preview = "preview attached" if (i - 1) in thumbnails else "NO preview"
            lines.append(
                f"{i}. [{c.provider}] \"{c.title}\" — {dur}, "
                f"{c.width}x{c.height} — {preview}"
            )
        listing = "\n".join(lines)

        prompt_text = (
            "You are selecting the best stock video clip for a scene in a "
            "YouTube video.\n\n"
            f"Scene description: {scene_prompt}\n"
            f"Needed clip duration: about {duration_seconds:.0f} seconds\n\n"
            "Candidates:\n"
            f"{listing}\n\n"
            "Score each candidate 0-100 for how well its actual visual "
            "content (subject, action, setting, mood) matches the scene "
            "description. Penalize clips much shorter than the needed "
            "duration. Return ONLY JSON in this exact shape:\n"
            '{"scores": [{"index": 1, "score": 92, "reason": "..."}, ...]}'
        )

        parts: list[Any] = [prompt_text]
        for i in sorted(thumbnails):
            parts.append(thumbnails[i])

        model = self._ensure_model()
        response = await asyncio.wait_for(
            asyncio.to_thread(
                model.generate_content,
                parts,
                generation_config={
                    "temperature": 0.2,
                    "max_output_tokens": 1024,
                    "response_mime_type": "application/json",
                },
            ),
            timeout=self._timeout,
        )

        from src.ai.providers.gemini import GeminiLLMProvider

        data = GeminiLLMProvider._parse_json_response(response.text)
        self._trace_generation(
            trace_id=trace_id,
            scene_prompt=scene_prompt,
            prompt_text=prompt_text,
            response=response,
            data=data,
            candidates=candidates,
            thumbnails=thumbnails,
        )
        raw_scores = data.get("scores") or data.get("results") or []
        if not isinstance(raw_scores, list):
            return None

        score_map: dict[int, tuple[float, str]] = {}
        for item in raw_scores:
            try:
                idx = int(item.get("index", item.get("candidate", 0)))
                score = float(item.get("score", 0))
            except (TypeError, ValueError):
                continue
            score_map[idx] = (
                max(0.0, min(100.0, score)),
                str(item.get("reason", ""))[:200],
            )
        if not score_map:
            return None

        results = []
        for i, c in enumerate(candidates, start=1):
            score, reason = score_map.get(i, (min(c.relevance, 50.0), "no score returned"))
            # Candidates without a preview get capped — the model had no
            # visual evidence for them.
            if (i - 1) not in thumbnails:
                score = min(score, 60.0)
            results.append((c, score, reason))
        results.sort(key=lambda t: t[1], reverse=True)
        return results

    # -------------------------------------------------------------------
    # Langfuse tracing
    # -------------------------------------------------------------------
    def _trace_generation(
        self,
        *,
        trace_id: str | None,
        scene_prompt: str,
        prompt_text: str,
        response: Any,
        data: dict[str, Any],
        candidates: list[StockVideoCandidate],
        thumbnails: dict[int, Any],
    ) -> None:
        """Record the ranking call as a Langfuse generation observation."""
        if self._langfuse is None:
            return
        try:
            usage = getattr(response, "usage_metadata", None)
            input_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
            output_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
            total_tokens = int(
                getattr(usage, "total_token_count", 0) or (input_tokens + output_tokens)
            )
            cost_usd = round(
                (input_tokens / 1000) * self._cost_input_per_1k
                + (output_tokens / 1000) * self._cost_output_per_1k,
                6,
            )
            # Fall back to a deterministic per-prompt trace id so ranking
            # calls made outside a workflow trace still group together.
            import hashlib

            effective_trace = trace_id or "stock-rank-" + hashlib.md5(
                scene_prompt.encode()
            ).hexdigest()[:16]
            self._langfuse.generation(
                trace_id=effective_trace,
                name="stock_video_rank",
                provider="gemini",
                model=self._model_name,
                input_content=prompt_text,
                output_content=data,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                cost_usd=cost_usd,
                metadata={
                    "scene_prompt": scene_prompt[:300],
                    "candidate_count": len(candidates),
                    "thumbnails_attached": len(thumbnails),
                    "scores": [
                        {"provider": c.provider, "id": c.media_id}
                        for c in candidates
                    ],
                },
            )
        except Exception as exc:
            self._logger.debug("stock_rank_langfuse_failed", error=str(exc))
