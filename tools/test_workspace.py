"""Disposable test roots with inherited Windows workspace permissions."""
from contextlib import contextmanager
from pathlib import Path
import shutil
import uuid

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def workspace_temporary_directory():
    # Ordinary inherited directory permissions also work under Windows
    # restricted tokens; Python 3.12.7 mkdtemp's private ACL does not.
    base = (ROOT / ".local/test-work").resolve()
    if not base.is_relative_to(ROOT.resolve()):
        raise ValueError("TEST_TEMP_PATH_ESCAPE")
    path = base / str(uuid.uuid4())
    path.mkdir(parents=True)
    try:
        yield path
    finally:
        resolved = path.resolve()
        if resolved.parent != base or path.is_symlink():
            raise ValueError("TEST_TEMP_CLEANUP_PATH_CHANGED")
        shutil.rmtree(resolved)


@contextmanager
def workbench_workspace():
    """Copy the UI runtime without duplicating the historical language archive."""
    with workspace_temporary_directory() as folder:
        shutil.copytree(ROOT / "schemas", folder / "schemas")
        shutil.copytree(ROOT / "data", folder / "data",
                        ignore=shutil.ignore_patterns("language", "__pycache__"))
        yield folder
