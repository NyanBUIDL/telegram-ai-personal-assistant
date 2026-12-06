from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = [
    ROOT / "USER_ACCEPTANCE_TEST_REPORT.md",
    ROOT / "USER_ACCEPTANCE_TEST_REPORT_V2.md",
    ROOT / "USER_ACCEPTANCE_TEST_REPORT_V3.md",
]


def _marked(channel: str) -> str:
    return "-100" + channel


REAL_IDS = (
    "-1001300523532",
    "-1001227549557",
    "-1001440023710",
    _marked("1315055119"),
    "-1001315055120",
)
OWNER_ID = "11343" + "27192"
OWNER_HANDLE = "Brian" + "Nguyen0x"
EXTRA_CHANNEL_IDS = (
    _marked("1345645558"),
    _marked("1689345720"),
)
REAL_NAMES = (
    "Coin68",
    "J2TEAM",
    "SD Capital",
    "5 Phút Crypto",
    "Group_68Trading",
    "ThuanCapital",
    "Thuan Capital",
)


def test_acceptance_reports_do_not_name_real_sources() -> None:
    for path in REPORTS:
        text = path.read_text(encoding="utf-8")
        for token in (*REAL_IDS, *REAL_NAMES):
            assert token not in text, f"{path.name} still contains {token}"


def test_leaked_captures_and_owner_identifiers_are_gone() -> None:
    capture_dir = ROOT / "dashboard-prototype" / ".playwright-cli"
    assert not capture_dir.exists()
    for folder in (ROOT / "design-audit-html" / "assets" / "before", ROOT / "design-audit-html" / "evidence"):
        if not folder.exists():
            continue
        leftover = [path.name for path in folder.iterdir() if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]
        assert leftover == []
    skip = {".git", ".venv", "node_modules", "__pycache__"}
    text_suffixes = {".py", ".md", ".yml", ".yaml", ".js", ".jsx", ".html", ".css", ".json", ".txt", ".log", ".toml"}
    forbidden = (OWNER_ID, OWNER_HANDLE, *EXTRA_CHANNEL_IDS, _marked("1315055119"))
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in skip for part in path.parts):
            continue
        if path.suffix.lower() not in text_suffixes:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for token in forbidden:
            assert token not in text, path


def test_playwright_dumps_do_not_keep_real_chat_ids() -> None:
    dumps = [
        path
        for folder in ROOT.rglob(".playwright-cli")
        if folder.is_dir()
        for path in folder.iterdir()
        if path.suffix in {".log", ".yml", ".yaml", ".txt"}
    ]
    blob = "\n".join(path.read_text(encoding="utf-8", errors="replace") for path in dumps)
    for token in REAL_IDS:
        assert token not in blob
    assert not any(path.name == "console-2026-07-28T04-27-23-149Z.log" for path in dumps)
