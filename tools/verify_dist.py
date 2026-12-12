import gzip
import tarfile
from importlib.metadata import version
from pathlib import Path
from zipfile import ZipFile

MODULES = ("riff/riff.py", "riff/logger.py", "riff/utils.py", "riff/violation.py")


def verify_dist(dist: Path) -> None:
    stem = f"riff-{version('riff')}"
    wheel = dist / f"{stem}-py3-none-any.whl"
    source = dist / f"{stem}.tar.gz"
    if set(dist.glob("*.whl")) | set(dist.glob("*.tar.gz")) != {wheel, source}:
        message = f"Expected only {wheel} and {source} in {dist}"
        raise SystemExit(message)

    with ZipFile(wheel) as archive:
        corrupt = archive.testzip()
        if corrupt is not None:
            message = f"Corrupt wheel member: {corrupt}"
            raise SystemExit(message)
        info = f"{stem}.dist-info"
        for name in (*MODULES, f"{info}/METADATA", f"{info}/entry_points.txt"):
            if not archive.getinfo(name).file_size:
                message = f"Empty wheel member: {name}"
                raise SystemExit(message)
    with gzip.open(source, "rb") as stream:
        with tarfile.open(fileobj=stream, mode="r:") as package:
            for name in (*MODULES, "pyproject.toml", "PKG-INFO"):
                member = package.getmember(f"{stem}/{name}")
                if not member.isfile() or not member.size:
                    message = f"Invalid source member: {name}"
                    raise SystemExit(message)
        # Tar ends before gzip checks the checksum and uncompressed length.
        stream.read()


if __name__ == "__main__":
    verify_dist(Path("dist"))
