import tarfile
from importlib.metadata import version
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest

from tools.verify_dist import verify_dist


def test_verify_dist(tmp_path: Path) -> None:
    stem = f"riff-{version('riff')}"
    wheel = tmp_path / f"{stem}-py3-none-any.whl"
    source = tmp_path / f"{stem}.tar.gz"
    with ZipFile(wheel, "w") as archive:
        for name in ("riff/riff.py", "riff/logger.py", "riff/violation.py"):
            archive.writestr(name, "payload")
        archive.writestr(f"{stem}.dist-info/METADATA", "Name: riff")
    with tarfile.open(source, "w:gz") as package:
        for name in (
            "riff/riff.py",
            "riff/logger.py",
            "riff/utils.py",
            "riff/violation.py",
            "pyproject.toml",
            "PKG-INFO",
        ):
            member = tarfile.TarInfo(f"{stem}/{name}")
            member.size = 1
            package.addfile(member, BytesIO(b"x"))

    with pytest.raises(KeyError, match="riff/utils.py"):
        verify_dist(tmp_path)
    with ZipFile(wheel, "a") as archive:
        archive.writestr("riff/utils.py", "payload")
    with pytest.raises(KeyError, match="entry_points"):
        verify_dist(tmp_path)
    with ZipFile(wheel, "a") as archive:
        archive.writestr(f"{stem}.dist-info/entry_points.txt", "riff = riff.riff:app")
    verify_dist(tmp_path)

    extra = tmp_path / "old.whl"
    extra.touch()
    with pytest.raises(SystemExit, match="Expected only"):
        verify_dist(tmp_path)
    extra.unlink()

    original = wheel.read_bytes()
    wheel.write_bytes(original.replace(b"payload", b"damaged"))
    with pytest.raises(SystemExit, match="Corrupt wheel member"):
        verify_dist(tmp_path)
    wheel.write_bytes(original)

    source.write_bytes(source.read_bytes()[:-1])
    with pytest.raises(EOFError):
        verify_dist(tmp_path)

    with tarfile.open(source, "w:gz"):
        pass
    with pytest.raises(KeyError, match="riff/riff.py"):
        verify_dist(tmp_path)
