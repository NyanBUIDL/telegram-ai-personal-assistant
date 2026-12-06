from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from tg_assistant.db.base import Base, Database
from tg_assistant.db.models import PendingAction, TelegramChat
from tg_assistant.runtime import Application


async def _run_confirmed_actions(database: Database, owner_id: int, sent: list[str]) -> None:
    app = object.__new__(Application)
    app.database = database
    app.user = SimpleNamespace(owner_id=owner_id)

    async def send_message(_chat_id: int, text: str, **_kwargs: object) -> None:
        sent.append(text)

    app.bot = SimpleNamespace(bot=SimpleNamespace(send_message=send_message))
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
async def test_group_learning_notice_says_queued_not_finished(tmp_path) -> None:
    database = Database(f"sqlite+aiosqlite:///{tmp_path / 'learn.db'}")
    async with database.engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    now = datetime.now(UTC)
    async with database.session() as session:
        session.add(TelegramChat(chat_id=-1001, title="Nhóm học", chat_type="supergroup"))
        session.add(
            PendingAction(
                action_type="enable_group_learning",
                requested_by=42,
                chat_id=-1001,
                payload={"limit": 1000},
                preview="Học group",
                status="confirmed",
                expires_at=now,
                confirmed_at=now,
            )
        )
    sent: list[str] = []
    try:
        await _run_confirmed_actions(database, 42, sent)
    finally:
        await database.close()

    assert sent
    notice = sent[0].casefold()
    assert "đang học" in notice
    assert "đã học xong" not in notice
