import io
import json
import shutil
import zipfile
from pathlib import Path
from datetime import datetime

DRIVE_ROOT = Path(__file__).parent.resolve() / "drive"
DRIVE_ROOT.mkdir(exist_ok=True)


def resolve_drive_path(target: str, base_dir: Path | None = None) -> Path | None:
    """Safely resolves a relative or ~/ path inside DRIVE_ROOT without path traversal."""
    cwd = base_dir or DRIVE_ROOT
    target = target.strip()
    if target in ("", "/", "~"):
        return DRIVE_ROOT
    if target.startswith("~/"):
        candidate = (DRIVE_ROOT / target[2:]).resolve()
    elif target.startswith("/"):
        candidate = (DRIVE_ROOT / target[1:]).resolve()
    else:
        candidate = (cwd / target).resolve()

    if candidate == DRIVE_ROOT or DRIVE_ROOT in candidate.parents:
        return candidate
    return None


class VirtualLinuxFS:
    def __init__(self):
        self.root = DRIVE_ROOT
        self.cwd = self.root
        self.active_file: Path | None = None

    def get_prompt_path(self) -> str:
        rel = self.cwd.relative_to(self.root)
        return "~" if str(rel) == "." else f"~/{rel.as_posix()}"

    def _resolve_safe_path(self, target: str) -> Path | None:
        return resolve_drive_path(target, self.cwd)

    # --- PER-FOLDER PERSISTENT SESSION MEMORY ---
    def load_folder_history(self) -> list[dict]:
        """Loads persistent chat history stored inside the current folder."""
        hist_file = self.cwd / ".history.json"
        if hist_file.exists():
            try:
                return json.loads(hist_file.read_text(encoding="utf-8"))
            except Exception:
                return []
        return [
            {
                "role": "assistant",
                "content": f"📂 Workspace **`{self.get_prompt_path()}`** ready. Ask the AI to create/edit files, click **`+`** to import, or type `help`.",
                "is_cli": True
            }
        ]

    def save_folder_history(self, messages: list[dict]):
        """Persists current folder conversation to .history.json."""
        hist_file = self.cwd / ".history.json"
        hist_file.write_text(json.dumps(messages[-40:], indent=2), encoding="utf-8")

    # --- IMPORT FILES / FOLDERS FROM PC ---
    def import_uploaded_files(self, uploaded_files) -> list[str]:
        saved_names = []
        for uf in uploaded_files:
            rel_path = Path(uf.name)
            safe_parts = [p for p in rel_path.parts if p not in ("..", ".", "/", "\\")]
            if not safe_parts:
                continue
            dest = (self.cwd / Path(*safe_parts)).resolve()
            if self.root not in dest.parents and dest != self.root:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(uf.getvalue())
            saved_names.append(Path(*safe_parts).as_posix())
            self.active_file = dest
        return saved_names

    # --- EXPORT CURRENT FOLDER AS ZIP ---
    def zip_current_folder(self) -> bytes:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for item in self.cwd.rglob("*"):
                if item.is_file() and not item.name.startswith("."):
                    zf.write(item, arcname=item.relative_to(self.cwd))
        return buf.getvalue()

    # --- LINUX CLI COMMAND EXECUTOR ---
    def execute(self, raw_cmd: str, chat_history: list[dict]) -> tuple[bool, str, bool]:
        parts = raw_cmd.strip().split()
        if not parts:
            return True, "", False

        cmd = parts[0].lower()
        arg = " ".join(parts[1:]).strip() if len(parts) > 1 else ""

        known_commands = {
            "mkdir", "cd", "ls", "ll", "pwd", "touch", "open",
            "mkfile", "new", "nano", "cat", "grep", "save", "clear",
            "rm", "tree", "help", "man", "--help"
        }
        if cmd not in known_commands:
            return False, "", False

        if cmd in ("help", "man", "--help"):
            active_name = self.active_file.name if self.active_file else "None"
            return True, (
                f"### 🖥️ AetherOS Virtual Linux CLI Guide\n"
                f"**Current Folder:** `{self.get_prompt_path()}` | **Active File:** `{active_name}`\n\n"
                "| Command | Example | What It Does |\n"
                "| :--- | :--- | :--- |\n"
                "| `mkdir <folder>` | `mkdir tech` | Create a new folder inside `drive/` |\n"
                "| `cd <folder>` | `cd tech` / `cd ..` / `cd ~` | Switch folder & auto-load its saved chat history |\n"
                "| `ls` / `tree` | `ls` / `tree` | List files & folders in current workspace |\n"
                "| `touch <file>` | `touch notes.md` | Create & open a file in the right-side IDE editor |\n"
                "| `save [file]` | `save` / `save report.md` | Append current conversation into a Markdown file |\n"
                "| `cat [file]` | `cat notes.md` | Print file contents directly in terminal |\n"
                "| `grep <word>` | `grep WebRTC` | Search keyword across all files in `drive/` |\n"
                "| `clear [file]` | `clear` | Reset chat & wipe active file content |\n"
                "| `rm <target>` | `rm notes.md` | Delete a file or folder |\n\n"
                "💡 **Pro Tip:** You can also tell the AI directly: *\"Create a folder `ai_agents` and write a summary inside `patterns.md`\"*."
            ), False

        if cmd == "pwd":
            active = self.active_file.name if self.active_file else "None"
            return True, f"📍 **Path:** `{self.get_prompt_path()}` | **Active File:** `{active}`", False

        if cmd == "mkdir":
            if not arg:
                return True, "❌ Usage: `mkdir <folder_name>`", False
            target = self._resolve_safe_path(arg)
            if not target:
                return True, "❌ Access denied.", False
            target.mkdir(parents=True, exist_ok=True)
            return True, f"📁 Created directory `{arg}` in `{self.get_prompt_path()}`", False

        if cmd == "cd":
            target_str = arg if arg else "~"
            target = self._resolve_safe_path(target_str)
            if not target or not target.exists() or not target.is_dir():
                return True, f"❌ `cd: {target_str}: No such directory`", False
            self.cwd = target
            if self.active_file and self.active_file.parent != self.cwd:
                self.active_file = None
            return True, f"📂 Switched to `{self.get_prompt_path()}`", False

        if cmd in ("ls", "ll"):
            items = [
                p for p in sorted(self.cwd.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
                if not p.name.startswith(".")
            ]
            if not items:
                return True, f"*(Directory `{self.get_prompt_path()}` is empty)*", False
            lines = []
            for item in items:
                if item.is_dir():
                    lines.append(f"📁 **{item.name}/**")
                else:
                    size_kb = round(item.stat().st_size / 1024, 1)
                    marker = " *(open)*" if self.active_file == item else ""
                    lines.append(f"📄 `{item.name}` ({size_kb} KB){marker}")
            return True, "\n".join(lines), False

        if cmd == "tree":
            lines = [f"📦 **{self.get_prompt_path()}**"]
            for p in sorted(self.cwd.rglob("*")):
                if p.name.startswith("."):
                    continue
                depth = len(p.relative_to(self.cwd).parts) - 1
                indent = " " * depth + ("📁 " if p.is_dir() else "📄 ")
                lines.append(f"{indent}`{p.name}`")
            return True, "\n".join(lines) if len(lines) > 1 else "*(Empty directory)*", False

        if cmd in ("touch", "open", "mkfile", "new", "nano"):
            if not arg:
                return True, f"❌ Usage: `{cmd} <filename.md>`", False
            if "." not in Path(arg).name:
                arg += ".md"
            target = self._resolve_safe_path(arg)
            if not target:
                return True, "❌ Invalid file path.", False
            target.parent.mkdir(parents=True, exist_ok=True)
            target.touch(exist_ok=True)
            self.active_file = target
            return True, f"📝 Opened `{target.name}` in `{self.get_prompt_path()}`", False

        if cmd == "cat":
            target = self._resolve_safe_path(arg) if arg else self.active_file
            if not target or not target.exists() or not target.is_file():
                return True, "❌ Specify an existing file (`cat <filename>`) or open one first.", False
            content = target.read_text(encoding="utf-8", errors="ignore").strip()
            return True, f"### 📄 `{target.name}`\n\n{content}" if content else f"📄 `{target.name}` is empty.", False

        if cmd == "grep":
            if not arg:
                return True, "❌ Usage: `grep <search_keyword>`", False
            matches = []
            for p in sorted(self.root.rglob("*")):
                if p.is_file() and not p.name.startswith("."):
                    try:
                        text = p.read_text(encoding="utf-8", errors="ignore")
                        for idx, line in enumerate(text.splitlines(), start=1):
                            if arg.lower() in line.lower():
                                rel = p.relative_to(self.root).as_posix()
                                matches.append(f"- **`~/{rel}:{idx}`** → `{line.strip()[:100]}`")
                    except Exception:
                        pass
            if not matches:
                return True, f"🔍 No matches found for `{arg}` across `drive/`.", False
            return True, f"### 🔍 Grep Results for `{arg}` ({len(matches)} hits)\n" + "\n".join(matches[:20]), False

        if cmd == "save":
            if arg:
                if "." not in Path(arg).name:
                    arg += ".md"
                target = self._resolve_safe_path(arg)
                if not target:
                    return True, "❌ Invalid file path.", False
                target.parent.mkdir(parents=True, exist_ok=True)
                self.active_file = target
            elif not self.active_file:
                self.active_file = self.cwd / "conversation.md"

            chat_turns = [m for m in chat_history if not m.get("is_cli")]
            if not chat_turns:
                return True, "⚠️ No conversation messages to save yet.", False

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            formatted = [f"\n---\n### 🕒 Saved Session ({timestamp})\n"]
            for m in chat_turns:
                label = "**User:**" if m["role"] == "user" else "**AI:**"
                formatted.append(f"{label}\n{m['content']}\n")

            with open(self.active_file, "a", encoding="utf-8") as f:
                f.write("\n".join(formatted))

            return True, f"💾 Saved conversation to `{self.get_prompt_path()}/{self.active_file.name}`", False

        if cmd == "clear":
            cleared_msg = ""
            if arg:
                target = self._resolve_safe_path(arg)
                if target and target.exists() and target.is_file():
                    target.write_text("", encoding="utf-8")
                    cleared_msg = f" & wiped `{target.name}`"
            elif self.active_file and self.active_file.exists():
                self.active_file.write_text("", encoding="utf-8")
                cleared_msg = f" & wiped `{self.active_file.name}`"

            return True, f"🧹 Cleared chat{cleared_msg}.", True

        if cmd == "rm":
            if not arg:
                return True, "❌ Usage: `rm <filename_or_folder>`", False
            target = self._resolve_safe_path(arg)
            if not target or not target.exists() or target == self.root:
                return True, f"❌ `rm: cannot remove '{arg}'`", False
            if target.is_dir():
                shutil.rmtree(target)
                return True, f"🗑️ Removed folder `{arg}/`", False
            else:
                if self.active_file == target:
                    self.active_file = None
                target.unlink()
                return True, f"🗑️ Removed file `{arg}`", False

        return False, "", False