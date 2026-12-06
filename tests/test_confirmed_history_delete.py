from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from tg_assistant.db.base import Base, Database
from tg_assistant.db.models import BackgroundJob, PendingAction, TelegramChat
from tg_assistant.runtime import Application


async def _rights(_chat_id: int) -> dict[str, bool]:
    return {"delete_messages": True, "send_messages": True}


async def _run_confirmed_actions(database: Database, owner_id: int) -> None:
    app = object.__new__(Application)
    app.database = database
    app.user = SimpleNamespace(owner_id=owner_id, get_actual_rights=_rights)
    app.stopping = asyncio.Event()

    async def stop_after_pass(_delay: float) -> None:
        app.stopping.set()

    original_sleep = asyncio.sleep
    asyncio.sleep = stop_after_pass  # type: ignore[method-assign]
    try:
        await app._execute_actions()
    finally:
        asyncio.sleep = original_sleep  # type: ignore[method-assign]


@pytest.mark.asyncio
async def test_second_history_delete_gets_its_own_job(tmp_path) -> None:
    database = Database(f"sqlite+aiosqlite:///{tmp_path / 'actions.db'}")
    async with database.engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    chat_id = -1000000000001
    now = datetime.now(UTC)
    async with database.session() as session:
        session.add(TelegramChat(chat_id=chat_id, title="Nguồn", chat_type="supergroup"))
        session.add(
            BackgroundJob(
                job_type="history_link_delete",
                payload={
                    "chat_id": chat_id,
                    "selected_message_ids": [1],
                    "mode": "images",
                },
                status="queued",
            )
        )
        session.add(
            PendingAction(
                action_type="delete_history_link_posts",
                requested_by=42,
                chat_id=chat_id,
                payload={
                    "mode": "keywords",
                    "keyword_terms": ["airdrop"],
                    "sender_ids": [],
                    "selection_type": "specific",
                    "selected_message_ids": [9],
                    "excluded_message_ids": [],
                    "max_message_id": 9,
                    "candidate_count": 1,
                },
                preview="Xóa bài 9",
                status="confirmed",
                expires_at=now,
                confirmed_at=now,
            )
        )
    try:
        await _run_confirmed_actions(database, 42)
        async with database.session() as session:
            jobs = list(
                (
                    await session.scalars(
                        select(BackgroundJob).where(
                            BackgroundJob.job_type == "history_link_delete"
                        )
                    )
                ).all()
            )
            action = await session.scalar(select(PendingAction))
        selections = [list((job.payload or {}).get("selected_message_ids", [])) for job in jobs]
        assert sorted(selections) == [[1], [9]]
        assert action is not None
        assert action.payload["job_id"] != jobs[0].id or len(jobs) == 2
        new_job = next(job for job in jobs if job.payload.get("selected_message_ids") == [9])
        assert action.payload["job_id"] == new_job.id
    finally:
        await database.close()
