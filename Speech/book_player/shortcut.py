"""Shared Windows identity for the Book Player window and Start menu shortcut."""
from ..engine.shortcut import SPEECH, install_shortcut

APP_ID = "Vayrshemon.BookPlayer"
APP_NAME = "Book Player"
ICON_PATH = SPEECH / "assets" / "book-player.ico"
ARGUMENTS = "-m Speech.book_player"


def install(folder=None):
    return install_shortcut(APP_NAME, APP_ID, ICON_PATH, ARGUMENTS, folder)


if __name__ == "__main__":
    print(install())
