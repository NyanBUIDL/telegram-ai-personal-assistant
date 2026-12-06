from __future__ import annotations

import pytest
from aiogram.filters import CommandObject
from sqlalchemy import select

from tg_assistant.db.base import Base, Database
from tg_assistant.db.models import PendingAction
from tg_assistant.policy import PolicyEngine
from tg_assistant.services.actions import PendingActionService
from tg_assistant.telegram.control_bot import ControlBot


class _Owner:
    id = 42


class _Message:
    def __init__(self) -> None:
        self.from_user = _Owner()
        self.answers: list[str] = []

    async def answer(self, text: str, **_kwargs: object) -> None:
        self.answers.append(text)


def _confirm_handler(bot: ControlBot):
    for handler in bot.router.observers["message"].handlers:
        callback = handler.callback
        if getattr(callback, "__name__", "") == "confirm":
            return callback
    raise AssertionError("Không thấy handler /confirm")


@pytest.mark.asyncio
async def test_confirm_command_replies_when_action_is_expired(tmp_path) -> None:
    database = Database(f"sqlite+aiosqlite:///{tmp_path / 'confirm.db'}")
    async with database.engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    service = PendingActionService(ttl_seconds=0)
    async with database.session() as session:
        action = await service.create(
            session,
            action_type="create_task",
            requested_by=42,
            payload={"title": "x"},
        )
        await session.commit()
        action_id = action.action_id
    bot = ControlBot("1:test", owner_id=42, database=database, policy=PolicyEngine())
    message = _Message()
    try:
        await _confirm_handler(bot)(
            message,
            CommandObject(command="confirm", args=action_id),
        )
        assert message.answers == ["Action đã hết hạn"]
        async with database.session() as session:
            stored = await session.get(PendingAction, action_id)
            pending = (
                await session.scalars(
                    select(PendingAction).where(PendingAction.status == "pending")
                )
            ).all()
        assert stored is not None and stored.status == "expired"
        assert pending == []
    finally:
        await bot.bot.session.close()
        await database.close()
