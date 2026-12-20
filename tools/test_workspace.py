"""Disposable test roots with inherited Windows workspace permissions."""
from contextlib import contextmanager
import os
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


@contextmanager
def desktop_ui_font():
    """Expose the Windows UI face to offscreen Qt only for the test using it."""
    from PySide6.QtGui import QFontDatabase, QGuiApplication

    font_id = -1
    if (os.name == 'nt' and QGuiApplication.platformName() == 'offscreen'
            and 'Segoe UI' not in QFontDatabase.families()):
        path = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts/segoeui.ttf'
        if path.is_file():
            font_id = QFontDatabase.addApplicationFont(str(path))
            if font_id == -1:
                raise RuntimeError(f'Could not load the desktop UI font from {path}')
    try:
        yield
    finally:
        if font_id != -1:
            QFontDatabase.removeApplicationFont(font_id)
