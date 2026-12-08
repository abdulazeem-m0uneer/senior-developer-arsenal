"""Files of one project's office: where they live, the running server's record and the event log.

State lives under ~/.agents/office/<project hash>/ ($ARSENAL_OFFICE_DIR), readable by the user only.
The folder exists only while an office is open. Standard library only.
"""
import hashlib
import json
import os
import shutil
import time
from pathlib import Path

SERVER_FILE = "server.json"
EVENTS_FILE = "events.jsonl"
STALE_SECONDS = 60  # a running server touches its record every few seconds


def state_root():
    return Path(os.environ.get("ARSENAL_OFFICE_DIR") or Path.home() / ".agents" / "office")


def project_root(cwd):
    """The repository that holds cwd, with every linked worktree mapped to it; otherwise cwd itself."""
    start = Path(cwd).resolve()
    for folder in (start, *start.parents):
        dot_git = folder / ".git"
        if dot_git.is_dir():
            return folder
        if dot_git.is_file():
            return _main_checkout(dot_git) or folder
    return start


def _main_checkout(dot_git):
    try:
        gitdir = dot_git.parent / dot_git.read_text(encoding="utf-8").split("gitdir:", 1)[1].strip()
        common = (gitdir / (gitdir / "commondir").read_text(encoding="utf-8").strip()).resolve()
    except (OSError, IndexError, UnicodeDecodeError):
        return None  # a submodule has no commondir and is a project of its own
    return common.parent if common.name == ".git" else common  # a bare repository is its own project


def office_dir(project):
    digest = hashlib.sha256(str(Path(project).resolve()).encode("utf-8", "surrogateescape")).hexdigest()
    return state_root() / digest[:16]


def write_server(folder, record):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    temporary = folder / f"{SERVER_FILE}.{os.getpid()}"
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        json.dump(record, handle)
    os.replace(temporary, folder / SERVER_FILE)


def read_server(folder):
    try:
        record = json.loads((folder / SERVER_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return record if isinstance(record, dict) else None


def is_open(folder):
    """True while a server keeps its record fresh. What a dead one left behind is deleted."""
    try:
        age = time.time() - (folder / SERVER_FILE).stat().st_mtime
    except OSError:
        return False
    if age <= STALE_SECONDS:
        return True
    shutil.rmtree(folder, ignore_errors=True)
    return False


def append_event(folder, event):
    descriptor = os.open(folder / EVENTS_FILE, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(descriptor, (json.dumps(event) + "\n").encode("utf-8"))  # one write, so lines never interleave
    finally:
        os.close(descriptor)


class EventTail:
    """Reads the complete lines added to the event log since the last call."""

    def __init__(self, folder):
        self.path = folder / EVENTS_FILE
        self.offset = 0

    def read(self):
        try:
            with open(self.path, "rb") as handle:
                handle.seek(self.offset)
                data = handle.read()
        except OSError:
            return []
        complete = data[: data.rfind(b"\n") + 1]
        self.offset += len(complete)
        events = []
        for line in complete.splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                continue
        return events
