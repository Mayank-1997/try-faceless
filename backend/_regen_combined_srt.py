"""One-off: regenerate the combined full-video .srt for a project using the
ACTUAL rendered part durations (parts must exist under
.render_parts_<workflow_id>/). No re-render, no LLM calls — $0.

Usage (inside container):
    python /app/_regen_combined_srt.py <project_id> <workflow_id>
"""

from __future__ import annotations

import asyncio
import sys
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.application.di.container import ServiceContainer
from src.application.services.project_service import ProjectService
from src.core.config import get_settings
from src.infrastructure.tasks.workflow_tasks import _combine_scene_subtitles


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

        scenes = [
            s for s in await service._scene_repo.get_by_project(project_id)
            if getattr(s, "workflow_id", workflow_id) == workflow_id
        ]
        print(f"[srt] scenes={len(scenes)}", flush=True)

        uri = await _combine_scene_subtitles(
            container, project, workflow_id, scenes, service=service
        )
        print(f"[srt] combined uri: {uri}", flush=True)
        await session.commit()

    await container.shutdown()
    await task_engine.dispose()


if __name__ == "__main__":
    asyncio.run(main(UUID(sys.argv[1]), UUID(sys.argv[2])))
