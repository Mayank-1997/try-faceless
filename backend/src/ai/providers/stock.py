"""Free stock image and video providers (Pexels, Pixabay, Unsplash).

These providers search and download free media from stock services.
They implement the same interfaces as Imagen and Veo so the gateways
can use them transparently.  Cost is always $0.00.

Supported services in priority order:
1. Pexels (requires API key)
2. Pixabay (requires API key)
3. Unsplash -- images only (requires API key)
"""

from __future__ import annotations

import asyncio
import re
from typing import Any
from urllib.parse import quote

import httpx

from src.ai.providers.stock_ranker import StockMediaRanker, StockVideoCandidate
from src.core.enums import AIProvider
from src.core.exceptions import AIProviderError, ProviderNotInitializedError
from src.core.interfaces import HealthStatus, ImageProvider, ProviderConfig, VideoProvider
from src.core.logging import get_logger


def _clean_query(prompt: str) -> str:
    """Turn a long visual description into a short search query."""
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", prompt)
    words = [w for w in text.split() if w]
    return " ".join(words) or "nature"


def _slug_text(url: str) -> str:
    """Extract readable words from a stock page URL slug."""
    slug = url.rstrip("/").rsplit("/", 1)[-1]
    return re.sub(r"[-_]+", " ", slug)


def _video_relevance(
    candidate: StockVideoCandidate,
    query_words: list[str],
    needed_duration: float,
) -> float:
    """Cheap metadata heuristic used to prefilter ranking candidates.

    Combines keyword overlap (title + page slug) with a duration-fit
    score so clips too short for the scene are deprioritised before
    the vision model ever sees them.
    """
    text = f"{candidate.title} {candidate.page_url}".lower()
    hits = sum(1 for w in query_words if w and re.search(rf"\b{re.escape(w.lower())}\b", text))
    overlap = hits / max(len(query_words), 1)

    if candidate.duration is None:
        duration_fit = 0.5
    elif candidate.duration <= 0:
        duration_fit = 0.0
    elif candidate.duration >= needed_duration:
        # Prefer clips close to the needed length; very long clips waste
        # render time but still work.
        duration_fit = max(0.4, 1.0 - (candidate.duration - needed_duration) / (needed_duration * 4))
    else:
        duration_fit = max(0.0, candidate.duration / needed_duration) * 0.8

    return round((overlap * 0.6 + duration_fit * 0.4) * 100.0, 2)


class _StockClient:
    """Async HTTP client that tries Pexels, Pixabay, and Unsplash."""

    def __init__(
        self,
        pexels_key: str,
        pixabay_key: str,
        unsplash_key: str,
        max_results: int,
        timeout: int,
        *,
        ranker: StockMediaRanker | None = None,
        rank_top_n: int = 5,
    ) -> None:
        self._pexels_key = pexels_key
        self._pixabay_key = pixabay_key
        self._unsplash_key = unsplash_key
        self._max_results = max(1, min(max_results, 20))
        self._timeout = timeout
        self._ranker = ranker
        self._rank_top_n = max(1, rank_top_n)
        self._logger = get_logger(__name__)

    async def _get(self, url: str, headers: dict[str, str] | None = None) -> bytes:
        async with httpx.AsyncClient(timeout=self._timeout, follow_redirects=True) as client:
            response = await client.get(url, headers=headers or {})
            response.raise_for_status()
            return response.content

    async def _get_json(self, url: str, headers: dict[str, str] | None = None) -> dict[str, Any]:
        data = await self._get(url, headers)
        import json

        return json.loads(data.decode("utf-8"))

    # -------------------------------------------------------------------
    # Pexels
    # -------------------------------------------------------------------
    async def _search_pexels_images(self, query: str) -> list[dict[str, Any]]:
        if not self._pexels_key:
            return []
        url = (
            f"https://api.pexels.com/v1/search?query={quote(query)}"
            f"&per_page={self._max_results}&orientation=landscape"
        )
        try:
            data = await self._get_json(url, {"Authorization": self._pexels_key})
            return [p for p in data.get("photos", []) if p.get("src", {}).get("large2x") or p.get("src", {}).get("large")]
        except Exception as exc:
            self._logger.warning("pexels_image_search_failed", error=str(exc))
            return []

    async def _search_pexels_videos(self, query: str) -> list[dict[str, Any]]:
        if not self._pexels_key:
            return []
        url = (
            f"https://api.pexels.com/videos/search?query={quote(query)}"
            f"&per_page={self._max_results}&orientation=landscape"
        )
        try:
            data = await self._get_json(url, {"Authorization": self._pexels_key})
            return [v for v in data.get("videos", []) if v.get("video_files")]
        except Exception as exc:
            self._logger.warning("pexels_video_search_failed", error=str(exc))
            return []

    # -------------------------------------------------------------------
    # Pixabay
    # -------------------------------------------------------------------
    async def _search_pixabay_images(self, query: str) -> list[dict[str, Any]]:
        if not self._pixabay_key:
            return []
        url = (
            f"https://pixabay.com/api/?key={quote(self._pixabay_key)}"
            f"&q={quote(query)}&image_type=photo&per_page={self._max_results}"
            f"&orientation=horizontal&safesearch=true"
        )
        try:
            data = await self._get_json(url)
            return [p for p in data.get("hits", []) if p.get("largeImageURL")]
        except Exception as exc:
            self._logger.warning("pixabay_image_search_failed", error=str(exc))
            return []

    async def _search_pixabay_videos(self, query: str) -> list[dict[str, Any]]:
        if not self._pixabay_key:
            return []
        url = (
            f"https://pixabay.com/api/videos/?key={quote(self._pixabay_key)}"
            f"&q={quote(query)}&per_page={self._max_results}"
        )
        try:
            data = await self._get_json(url)
            hits = data.get("hits", [])
            valid = []
            for h in hits:
                videos = h.get("videos", {})
                if videos.get("large", {}).get("url") or videos.get("medium", {}).get("url") or videos.get("small", {}).get("url"):
                    valid.append(h)
            return valid
        except Exception as exc:
            self._logger.warning("pixabay_video_search_failed", error=str(exc))
            return []

    # -------------------------------------------------------------------
    # Unsplash (images only)
    # -------------------------------------------------------------------
    async def _search_unsplash_images(self, query: str) -> list[dict[str, Any]]:
        if not self._unsplash_key:
            return []
        url = (
            f"https://api.unsplash.com/search/photos?query={quote(query)}"
            f"&per_page={self._max_results}&orientation=landscape"
        )
        try:
            data = await self._get_json(url, {"Authorization": f"Client-ID {self._unsplash_key}"})
            return [p for p in data.get("results", []) if p.get("urls", {}).get("regular")]
        except Exception as exc:
            self._logger.warning("unsplash_image_search_failed", error=str(exc))
            return []

    async def download_image(self, prompt: str) -> bytes:
        """Find and download a free stock image."""
        query = _clean_query(prompt)
        self._logger.info("stock_image_search", query=query)

        # Pexels
        for result in await self._search_pexels_images(query):
            url = result.get("src", {}).get("large2x") or result.get("src", {}).get("large")
            try:
                return await self._get(str(url))
            except Exception as exc:
                self._logger.warning("pexels_image_download_failed", url=url, error=str(exc))

        # Pixabay
        for result in await self._search_pixabay_images(query):
            url = result.get("largeImageURL")
            try:
                return await self._get(str(url))
            except Exception as exc:
                self._logger.warning("pixabay_image_download_failed", url=url, error=str(exc))

        # Unsplash
        for result in await self._search_unsplash_images(query):
            url = result.get("urls", {}).get("regular")
            try:
                return await self._get(str(url))
            except Exception as exc:
                self._logger.warning("unsplash_image_download_failed", url=url, error=str(exc))

        raise AIProviderError("stock_image", "No free stock image found for the prompt")

    async def search_video_candidates(
        self,
        prompt: str,
        *,
        duration_seconds: float = 5.0,
        trace_id: str | None = None,
    ) -> list[StockVideoCandidate]:
        """Collect ranked stock-video candidates for a prompt.

        Gathers results from Pexels and Pixabay, scores them with the
        metadata heuristic, and — when a ranker is configured — refines
        the top candidates with a vision LLM.  Returns best-first.
        """
        query = _clean_query(prompt)
        self._logger.info("stock_video_search", query=query)
        query_words = [w for w in query.lower().split() if len(w) > 2]

        candidates: list[StockVideoCandidate] = []
        for result in await self._search_pexels_videos(query):
            candidate = self._pexels_candidate(result)
            if candidate is not None:
                candidates.append(candidate)
        for hit in await self._search_pixabay_videos(query):
            candidate = self._pixabay_candidate(hit)
            if candidate is not None:
                candidates.append(candidate)

        for c in candidates:
            c.relevance = _video_relevance(c, query_words, duration_seconds)
        candidates.sort(key=lambda c: c.relevance, reverse=True)

        if self._ranker is not None:
            top_n = min(len(candidates), self._rank_top_n)
            finalists = candidates[:top_n]
            rest = candidates[top_n:]
            ranked = await self._ranker.rank(
                prompt, duration_seconds, finalists, trace_id=trace_id
            )
            candidates = ranked + rest

        return candidates

    @staticmethod
    def _pexels_candidate(result: dict[str, Any]) -> StockVideoCandidate | None:
        files = sorted(
            (f for f in result.get("video_files", []) if f.get("link")),
            key=lambda f: f.get("width", 0),
            reverse=True,
        )
        if not files:
            return None
        best = files[0]
        thumbnail = None
        pictures = result.get("video_pictures") or []
        if pictures and pictures[0].get("picture"):
            thumbnail = pictures[0]["picture"]
        page_url = str(result.get("url") or "")
        title = _slug_text(page_url) or "pexels video"
        return StockVideoCandidate(
            provider="pexels",
            media_id=str(result.get("id", "")),
            page_url=page_url,
            title=title,
            duration=result.get("duration"),
            width=best.get("width") or result.get("width") or 0,
            height=best.get("height") or result.get("height") or 0,
            download_url=str(best["link"]),
            thumbnail_url=thumbnail,
        )

    @staticmethod
    def _pixabay_candidate(hit: dict[str, Any]) -> StockVideoCandidate | None:
        videos = hit.get("videos", {})
        download_url = None
        thumbnail = None
        width = height = 0
        for key in ("large", "medium", "small"):
            entry = videos.get(key) or {}
            if entry.get("url"):
                download_url = entry["url"]
                thumbnail = entry.get("thumbnail") or thumbnail
                width = entry.get("width") or 0
                height = entry.get("height") or 0
                break
        if not download_url:
            return None
        page_url = str(hit.get("pageURL") or "")
        tags = str(hit.get("tags") or "")
        title = f"{tags} {_slug_text(page_url)}".strip() or "pixabay video"
        return StockVideoCandidate(
            provider="pixabay",
            media_id=str(hit.get("id", "")),
            page_url=page_url,
            title=title,
            duration=hit.get("duration"),
            width=width,
            height=height,
            download_url=str(download_url),
            thumbnail_url=thumbnail,
            extra={
                "views": hit.get("views"),
                "downloads": hit.get("downloads"),
                "likes": hit.get("likes"),
            },
        )

    async def download_video(
        self,
        prompt: str,
        *,
        duration_seconds: float = 5.0,
        trace_id: str | None = None,
    ) -> bytes:
        """Find, rank, and download the best-matching stock video."""
        candidates = await self.search_video_candidates(
            prompt, duration_seconds=duration_seconds, trace_id=trace_id
        )
        if not candidates:
            raise AIProviderError("stock_video", "No free stock video found for the prompt")

        last_exc: Exception | None = None
        for candidate in candidates:
            try:
                return await self._get(candidate.download_url)
            except Exception as exc:
                last_exc = exc
                self._logger.warning(
                    "stock_video_download_failed",
                    provider=candidate.provider,
                    media_id=candidate.media_id,
                    url=candidate.download_url[:160],
                    error=str(exc),
                )
        raise AIProviderError(
            "stock_video",
            f"No free stock video could be downloaded: {last_exc}",
        )


class StockImageProvider(ImageProvider):
    """Free stock image provider (Pexels, Pixabay, Unsplash)."""

    def __init__(self) -> None:
        self._config: ProviderConfig | None = None
        self._client: _StockClient | None = None
        self._logger = get_logger(__name__)
        self._initialized = False

    @property
    def provider_name(self) -> AIProvider:
        return AIProvider.STOCK_IMAGE

    async def initialize(self, config: ProviderConfig) -> None:
        self._config = config
        extra = config.extra or {}
        self._client = _StockClient(
            pexels_key=extra.get("pexels_api_key", ""),
            pixabay_key=extra.get("pixabay_api_key", ""),
            unsplash_key=extra.get("unsplash_api_key", ""),
            max_results=extra.get("max_results", 5),
            timeout=extra.get("request_timeout", 20),
        )
        self._initialized = True
        self._logger.info(
            "stock_image_provider_initialized",
            pexels=bool(extra.get("pexels_api_key")),
            pixabay=bool(extra.get("pixabay_api_key")),
            unsplash=bool(extra.get("unsplash_api_key")),
        )

    def _ensure_initialized(self) -> None:
        if not self._initialized or self._client is None:
            raise ProviderNotInitializedError(self.provider_name.value)

    async def generate_image(
        self,
        prompt: str,
        *,
        width: int = 1920,
        height: int = 1080,
        negative_prompt: str | None = None,
        seed: int | None = None,
        **kwargs: Any,
    ) -> bytes:
        """Download a free stock image matching the prompt."""
        self._ensure_initialized()
        assert self._client is not None
        return await self._client.download_image(prompt)

    def calculate_cost(self, width: int, height: int) -> float:
        """Free stock media costs $0.00."""
        return 0.0

    async def health_check(self) -> HealthStatus:
        """Stock provider is healthy if at least one API key is configured."""
        if self._client is None:
            return HealthStatus.NOT_INITIALIZED
        return HealthStatus.HEALTHY

    async def shutdown(self) -> None:
        self._initialized = False
        self._client = None


class StockVideoProvider(VideoProvider):
    """Free stock video provider (Pexels, Pixabay)."""

    def __init__(self) -> None:
        self._config: ProviderConfig | None = None
        self._client: _StockClient | None = None
        self._logger = get_logger(__name__)
        self._initialized = False

    @property
    def provider_name(self) -> AIProvider:
        return AIProvider.STOCK_VIDEO

    async def initialize(self, config: ProviderConfig) -> None:
        self._config = config
        extra = config.extra or {}
        ranker = None
        if extra.get("video_ranking_enabled", True) and extra.get("gemini_api_key"):
            ranker = StockMediaRanker(
                api_key=extra["gemini_api_key"],
                model=extra.get("ranker_model") or "gemini-2.5-flash",
                timeout=extra.get("ranker_timeout", 60),
                max_candidates=extra.get("video_rank_top_n", 5),
                langfuse_client=extra.get("langfuse_client"),
                cost_input_per_1k=extra.get("ranker_cost_input_per_1k", 0.0003),
                cost_output_per_1k=extra.get("ranker_cost_output_per_1k", 0.0015),
            )
            self._logger.info("stock_video_ranking_enabled", model=ranker._model_name)
        else:
            self._logger.info("stock_video_ranking_disabled")
        self._client = _StockClient(
            pexels_key=extra.get("pexels_api_key", ""),
            pixabay_key=extra.get("pixabay_api_key", ""),
            unsplash_key="",  # no videos on Unsplash
            max_results=extra.get("max_results", 5),
            timeout=extra.get("request_timeout", 20),
            ranker=ranker,
            rank_top_n=extra.get("video_rank_top_n", 5),
        )
        self._initialized = True
        self._logger.info(
            "stock_video_provider_initialized",
            pexels=bool(extra.get("pexels_api_key")),
            pixabay=bool(extra.get("pixabay_api_key")),
        )

    def _ensure_initialized(self) -> None:
        if not self._initialized or self._client is None:
            raise ProviderNotInitializedError(self.provider_name.value)

    async def generate_video(
        self,
        prompt: str,
        *,
        duration_seconds: float = 5.0,
        width: int = 1920,
        height: int = 1080,
        fps: int = 30,
        negative_prompt: str | None = None,
        seed: int | None = None,
        trace_id: str | None = None,
        **kwargs: Any,
    ) -> bytes:
        """Download the best-matching free stock video for the prompt."""
        self._ensure_initialized()
        assert self._client is not None
        return await self._client.download_video(
            prompt, duration_seconds=duration_seconds, trace_id=trace_id
        )

    def calculate_cost(self, duration_seconds: float, resolution: str) -> float:
        """Free stock media costs $0.00."""
        return 0.0

    async def health_check(self) -> HealthStatus:
        """Stock provider is healthy if at least one API key is configured."""
        if self._client is None:
            return HealthStatus.NOT_INITIALIZED
        return HealthStatus.HEALTHY

    async def shutdown(self) -> None:
        self._initialized = False
        self._client = None
