"""Human approval for AI edits to existing files, with a backup before each change."""
import difflib
import json
import time
import uuid
from pathlib import Path

from cli_engin import DRIVE_ROOT

ROOT = Path(DRIVE_ROOT).resolve()
PENDING = ROOT / ".pending.json"
BACKUPS = ROOT / ".backups"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def list_pending() -> list:
    try:
        return json.loads(PENDING.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _save(items: list) -> None:
    PENDING.write_text(json.dumps(items, indent=2), encoding="utf-8")


def propose(target: Path, content: str, append: bool = False) -> str:
    """Queue a change to an existing file. Nothing is written until approval."""
    target = Path(target).resolve()
    old = _read(target)
    new = old + "\n\n" + content if append else content
    item = {
        "id": uuid.uuid4().hex[:8],
        "path": target.relative_to(ROOT).as_posix(),
        "old": old,
        "new": new,
    }
    _save(list_pending() + [item])
    return item["id"]


def make_diff(item: dict) -> str:
    return "\n".join(difflib.unified_diff(
        item["old"].splitlines(), item["new"].splitlines(),
        fromfile="current", tofile="proposed", lineterm="",
    ))


def reject(item_id: str) -> None:
    _save([i for i in list_pending() if i["id"] != item_id])


def approve(item_id: str) -> str:
    item = next((i for i in list_pending() if i["id"] == item_id), None)
    if item is None:
        return "Change not found."
    target = (ROOT / item["path"]).resolve()
    if not target.is_relative_to(ROOT) or not target.is_file():
        reject(item_id)
        return "File no longer exists. Change discarded."
    if _read(target) != item["old"]:
        reject(item_id)
        return "File changed after this proposal. Change discarded, ask the AI again."
    BACKUPS.mkdir(exist_ok=True)
    backup = BACKUPS / f"{int(time.time())}_{item_id}_{target.name}"
    backup.write_bytes(target.read_bytes())
    target.write_text(item["new"], encoding="utf-8")
    reject(item_id)
    return f"Applied change to {item['path']}"