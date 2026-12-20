"""Windows identity and optional per-user Start menu installation."""
from pathlib import Path

APP_ID = "Vayrshemon.SpeechEngine"
APP_NAME = "Speech Engine"
SPEECH = Path(__file__).resolve().parents[1]
ICON_PATH = SPEECH / "assets" / "speech-engine.ico"
TARGET = SPEECH.parent / ".venv" / "Scripts" / "pythonw.exe"
ARGUMENTS = "-m Speech.engine app"


def install(folder=None):
    return install_shortcut(APP_NAME, APP_ID, ICON_PATH, ARGUMENTS, folder)


def install_shortcut(name, app_id, icon_path, arguments, folder=None):
    # Only the one-time shortcut writer needs pywin32. The listener does not.
    import pythoncom
    from win32com.propsys import propsys, pscon
    from win32com.shell import shell, shellcon
    from win32com.storagecon import STGM_READ

    if folder is None:
        folder = shell.SHGetFolderPath(0, shellcon.CSIDL_PROGRAMS, None, 0)
    path = Path(folder).resolve(strict=True) / (name + ".lnk")
    for asset in (TARGET, icon_path):
        if not asset.is_file():
            raise FileNotFoundError(asset)

    def link():
        return pythoncom.CoCreateInstance(shell.CLSID_ShellLink, None,
                                          pythoncom.CLSCTX_INPROC_SERVER, shell.IID_IShellLink)

    if not path.exists() and not path.is_symlink():
        shortcut = link()
        shortcut.SetPath(str(TARGET))
        shortcut.SetArguments(arguments)
        shortcut.SetWorkingDirectory(str(SPEECH.parent))
        shortcut.SetDescription(name)
        shortcut.SetIconLocation(str(icon_path), 0)
        props = shortcut.QueryInterface(propsys.IID_IPropertyStore)
        props.SetValue(pscon.PKEY_AppUserModel_ID, propsys.PROPVARIANTType(app_id, pythoncom.VT_LPWSTR))
        props.Commit()
        shortcut.QueryInterface(pythoncom.IID_IPersistFile).Save(str(path), True)

    # Read back a fresh Shell object. Never overwrite a same-name shortcut.
    saved = link()
    saved.QueryInterface(pythoncom.IID_IPersistFile).Load(str(path), STGM_READ)
    props = saved.QueryInterface(propsys.IID_IPropertyStore)
    icon, index = saved.GetIconLocation()
    if (Path(saved.GetPath(shell.SLGP_RAWPATH)[0]) != TARGET or
            saved.GetArguments() != arguments or Path(saved.GetWorkingDirectory()) != SPEECH.parent or
            Path(icon) != icon_path or index != 0 or
            props.GetValue(pscon.PKEY_AppUserModel_ID).GetValue() != app_id):
        raise FileExistsError(f"Different shortcut at {path}. Left intact.")
    return path


if __name__ == "__main__":
    print(install())
