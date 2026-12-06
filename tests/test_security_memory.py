from __future__ import annotations

import pytest

from tg_assistant.security import EncryptedSession, contains_secret, redact
from tg_assistant.services.memory import MemoryService


class _MemorySecretStore:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}

    def get(self, name: str) -> str | None:
        return self.values.get(name)

    def set(self, name: str, value: str) -> None:
        self.values[name] = value


def test_telethon_session_file_round_trip(tmp_path) -> None:
    source = tmp_path / "account.session"
    encrypted = tmp_path / "account.session.enc"
    restored = tmp_path / "restored.session"
    payload = b"SQLite format 3\x00telethon-session"
    source.write_bytes(payload)
    crypto = EncryptedSession(_MemorySecretStore())

    crypto.encrypt_file(source, encrypted)
    assert encrypted.read_bytes() != payload
    crypto.decrypt_file(encrypted, restored)

    assert restored.read_bytes() == payload
    assert crypto.store.get("session_encryption_key")


def test_secret_redaction() -> None:
    token = "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi"
    value = {"token": token, "message": f"bot token={token}"}
    redacted = redact(value)
    assert redacted["token"] == "[REDACTED]"
    assert token not in redacted["message"]
    assert contains_secret(token)


def test_api_key_fields_and_phone_numbers_are_redacted() -> None:
    value = {
        "openai_api_key": "super-secret-value",
        "apiKey": "another-secret",
        "keyword_terms": ["airdrop"],
        "note": "Gọi +84901234567 hoặc 0912345678",
    }

    redacted = redact(value)

    assert redacted["openai_api_key"] == "[REDACTED]"
    assert redacted["apiKey"] == "[REDACTED]"
    assert redacted["keyword_terms"] == ["airdrop"]
    assert "+84901234567" not in redacted["note"]
    assert "0912345678" not in redacted["note"]
    assert "[REDACTED]" in redacted["note"]


def test_coingecko_key_is_detected_and_redacted() -> None:
    key = "CG-exampleSecretKey123456789012345"

    assert contains_secret(key)
    assert key not in str(redact(f"coingecko={key}"))


@pytest.mark.asyncio
async def test_memory_scope_and_confirmation(session) -> None:
    service = MemoryService()
    with pytest.raises(PermissionError):
        await service.create(
            session,
            content="Quy ước viết báo cáo ngắn gọn",
            memory_type="semantic",
            scope_type="private",
            scope_id=None,
            confirmed=False,
        )
    memory = await service.create(
        session,
        content="Quy ước viết báo cáo ngắn gọn",
        memory_type="semantic",
        scope_type="private",
        scope_id=None,
        confirmed=True,
    )
    assert memory.status == "active"


@pytest.mark.asyncio
async def test_memory_rejects_secret(session) -> None:
    with pytest.raises(ValueError):
        await MemoryService().create(
            session,
            content="token=123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi",
            memory_type="semantic",
            scope_type="private",
            scope_id=None,
            confirmed=True,
        )
