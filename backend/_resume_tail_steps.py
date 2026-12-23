"""One-off resume script: re-run VOICE_GENERATION + SUBTITLE_GENERATION +
RENDERING for a completed workflow whose voice step failed (Edge TTS 403)
and whose subtitles were never burned into the video.

Runs the exact same step handlers as ``_run_workflow`` but skips steps that
already produced output (thumbnail/seo) to avoid duplicate asset rows.
Re-running voice+subtitle creates NEWER asset rows — asset queries order by
created_at DESC so the fresh assets win automatically; no deletion needed.
Cost: $0 — Edge TTS is free, SRT generation is free, ffmpeg render is free.

Usage (inside container):
    python /app/_resume_tail_steps.py <project_id> <workflow_id>
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.application.di.container import ServiceContainer
from src.application.services.project_service import ProjectService
from src.core.config import get_settings
from src.core.enums import WorkflowStep
from src.infrastructure.tasks.workflow_tasks import (
    _build_initial_state,
    _create_step_output,
    _hydrate_workflow_state,
    _save_workflow_state,
)
from src.workflow.engine import WorkflowEngine
from src.ai.agents.research.workflow import ResearchWorkflowGraph
from src.ai.agents.script.workflow import ScriptWorkflowGraph
from src.ai.agents.storyboard.workflow import StoryboardWorkflowGraph

# Steps to (re)execute, in order. THUMBNAIL/SEO outputs are copied from the
# saved state. SUBTITLE_GENERATION re-runs because the old SRTs were built
# from narration containing [sN]/[TRANSITION] artifacts.
# Override via argv[3]: comma-separated step names, e.g. "rendering".
_DEFAULT_STEPS = [
    WorkflowStep.VOICE_GENERATION.value,
    WorkflowStep.SUBTITLE_GENERATION.value,
    WorkflowStep.RENDERING.value,
]


def _steps_from_argv() -> list[str]:
    if len(sys.argv) > 3 and sys.argv[3].strip():
        return [s.strip() for s in sys.argv[3].split(",") if s.strip()]
    return list(_DEFAULT_STEPS)


async def main(project_id: UUID, workflow_id: UUID) -> None:
    settings = get_settings()
    is_sqlite = settings.database.url.startswith("sqlite")
    engine_kwargs = {"echo": settings.database.echo, "pool_pre_ping": not is_sqlite}
    if not is_sqlite:
        engine_kwargs["pool_recycle"] = 3600
    task_engine = create_async_engine(settings.database.url, **engine_kwargs)
    session_factory = async_sessionmaker(
        bind=task_engine, class_=AsyncSession,
        expire_on_commit=False, autoflush=False,
    )

    container = ServiceContainer()
    async with session_factory() as session:
        service = ProjectService(session)
        project = await service._project_repo.get_by_id(project_id)
        if project is None:
            raise ValueError(f"Project {project_id} not found")

        await container.initialize()
        print(f"[resume] container initialized; project={project.title!r}", flush=True)

        engine = WorkflowEngine()
        engine.register_workflow(ResearchWorkflowGraph())
        engine.register_workflow(ScriptWorkflowGraph())
        engine.register_workflow(StoryboardWorkflowGraph())

        state = _build_initial_state(project)
        await _hydrate_workflow_state(state, service, project, workflow_id)

        # One Langfuse trace per resumed session — mirrors _run_workflow so
        # resumed runs show up grouped under the same session_id.
        langfuse = getattr(container, "langfuse_client", None)
        langfuse_trace_id = None
        if langfuse is not None:
            langfuse_trace_id = langfuse.start_trace(
                name=f"workflow-resume: {project.title}",
                user_id=str(project.owner_id) if project.owner_id else None,
                session_id=str(workflow_id),
                metadata={
                    "project_id": str(project_id),
                    "workflow_id": str(workflow_id),
                    "trigger": "resume-script",
                },
            )
        if langfuse_trace_id:
            state.metadata.custom["langfuse_trace_id"] = langfuse_trace_id

        pkg = state.storyboard.metadata.get("storyboard_package") or {}
        n_scenes = len(pkg.get("scene_packages", []))
        print(f"[resume] hydrated: storyboard_package scenes={n_scenes}", flush=True)
        if n_scenes == 0:
            raise RuntimeError("storyboard_package empty after hydration — aborting")

        # Preserve SEO + thumbnail outputs from the previously saved state so
        # the new workflow_state.json stays complete without re-running those
        # (paid/LLM or duplicate-asset) steps.
        old_state_path = (
            Path(container.config.storage.local_path)
            / "workflow_state" / str(project_id) / str(workflow_id) / "workflow_state.json"
        )
        if old_state_path.is_file():
            try:
                old = json.loads(old_state_path.read_text(encoding="utf-8"))
                old_custom = (old.get("metadata") or {}).get("custom") or {}
                for key in ("seo", "thumbnail_uri"):
                    if old_custom.get(key) is not None:
                        state.metadata.custom[key] = old_custom[key]
                print(f"[resume] preserved keys from old state: "
                      f"{[k for k in ('seo','thumbnail_uri') if old_custom.get(k) is not None]}", flush=True)
            except Exception as exc:
                print(f"[resume] old state restore failed (non-fatal): {exc}", flush=True)

        for step in _steps_from_argv():
            print(f"[resume] >>> running step: {step}", flush=True)
            state = await _create_step_output(
                service=service,
                engine=engine,
                container=container,
                workflow_state=state,
                project=project,
                workflow_id=workflow_id,
                step=step,
            )
            await session.commit()
            state_key = await _save_workflow_state(state, container, project_id, workflow_id)
            if state_key:
                wf = await service._workflow_repo.get_by_id(workflow_id)
                if wf:
                    wf.save_checkpoint(state_key)
                    await service._workflow_repo.update(wf)
                    await session.commit()
            print(f"[resume] <<< step done: {step}", flush=True)

        print(f"[resume] ALL DONE — final_video_path="
              f"{state.metadata.custom.get('final_video_path')}", flush=True)

        if langfuse is not None and langfuse_trace_id:
            langfuse.update_trace(
                trace_id=langfuse_trace_id,
                output={
                    "status": "completed",
                    "final_video_path": state.metadata.custom.get("final_video_path", ""),
                    "total_cost_usd": state.cost.total_cost_usd,
                    "total_tokens": state.token_usage.total_tokens,
                },
            )

    await container.shutdown()
    await task_engine.dispose()


if __name__ == "__main__":
    pid = UUID(sys.argv[1])
    wid = UUID(sys.argv[2])
    asyncio.run(main(pid, wid))
