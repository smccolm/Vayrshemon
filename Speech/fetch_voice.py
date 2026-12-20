"""One explicit setup action. Rendering never calls this module."""
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

from .native import require
from .voice import BASE, FILES, LOCAL


def fetch():
    install(BASE, FILES, LOCAL / "voice")


def install(base, files, folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, expected in files.items():
        target = folder / Path(name).name
        if target.exists():
            require(sha256(target.read_bytes()).hexdigest() == expected,
                    f"Unexpected asset hash for {name}")
            continue
        with NamedTemporaryFile(dir=folder, suffix=".tmp", delete=False) as tmp:
            scratch = Path(tmp.name)
        try:
            h = sha256()
            with urlopen(f"{base}/{name}", timeout=90) as response, scratch.open("wb") as stream:
                require(response.url.startswith("https://"), "HTTPS required")
                for block in iter(lambda: response.read(1 << 20), b""):
                    require(stream.tell() + len(block) <= 330_000_000, "Download exceeds limit")
                    stream.write(block)
                    h.update(block)
            require(h.hexdigest() == expected, f"Checksum mismatch for {name}")
            scratch.rename(target)
        finally:
            scratch.unlink(missing_ok=True)


if __name__ == "__main__":
    fetch()
