from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = [
    ROOT / "USER_ACCEPTANCE_TEST_REPORT.md",
    ROOT / "USER_ACCEPTANCE_TEST_REPORT_V2.md",
    ROOT / "USER_ACCEPTANCE_TEST_REPORT_V3.md",
]
REAL_IDS = (
    "-1001300523532",
    "-1001227549557",
    "-1001440023710",
    "-1001315055119",
    "-1001315055120",
)
REAL_NAMES = (
    "Coin68",
    "J2TEAM",
    "SD Capital",
    "5 Phút Crypto",
    "Group_68Trading",
)


def test_acceptance_reports_do_not_name_real_sources() -> None:
    for path in REPORTS:
        text = path.read_text(encoding="utf-8")
        for token in (*REAL_IDS, *REAL_NAMES):
            assert token not in text, f"{path.name} still contains {token}"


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
